import socket, time, json, re, sys, os

IPS = ['52.49.32.208','63.32.253.39','52.211.245.58']
DUR = int(sys.argv[1]) if len(sys.argv) > 1 else 180
IV  = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
OUT_ACT = '/tmp/i29155_act.jsonl'
OUT_KW  = '/tmp/i29155_kw.txt'
OUT_CLI = '/tmp/i29155_clients.jsonl'
OUT_SUM = '/tmp/i29155_summary.txt'
OUT_FQ_A = '/tmp/i29155_fqdn_start.txt'
OUT_FQ_B = '/tmp/i29155_fqdn_end.txt'
KW = ['storedvalue','wbiprod','dxcrg','dxrwg','currys','smartpay','xoxoday','tangocard','rewardlink','youronlinevouchers']
SELF_IPS = set(IPS)

def mgr(what, ip=None, timeout=5, maxread=500000):
    order = ([ip] if ip else []) + [x for x in IPS if x != ip]
    for ipp in order:
        try:
            s = socket.create_connection((ipp, 80), timeout=3); s.settimeout(timeout)
            s.sendall(('GET cache_object://localhost/%s HTTP/1.1\r\nHost: localhost\r\nUser-Agent: Mozilla/5.0\r\nConnection: close\r\n\r\n' % what).encode())
            d = b''
            while True:
                x = s.recv(65536)
                if not x: break
                d += x
                if len(d) > maxread: break
            s.close()
            return d.split(b'\r\n\r\n', 1)[1] if b'\r\n\r\n' in d else d, ipp
        except Exception:
            continue
    return None, None

def parse_active(body):
    txt = body.decode('utf8', 'replace')
    out = []
    for m in re.finditer(r'Connection: (0x[0-9a-f]+)(.*?)(?=\nConnection: |\Z)', txt, re.S):
        cid = m.group(1); blk = m.group(2)
        def g(pat):
            mm = re.search(pat, blk)
            return mm.group(1) if mm else ''
        remote = g(r'remote: (\S+)'); local = g(r'local: (\S+)')
        uri = g(r'\nuri (\S+)'); lt = g(r'logType (\S+)')
        start = g(r'start (\d+\.\d+)')
        fd = g(r'FD (\d+),')
        if not remote:
            continue
        # skip manager self requests
        if remote.split(':')[0] in SELF_IPS and (local.endswith(':80') or 'cache_object' in uri):
            continue
        out.append([remote, local, uri, lt, start, fd])
    return out

def scan_kw(txt):
    low = txt.lower()
    return [k for k in KW if k in low]

t0 = time.time(); end = t0 + DUR
f_act = open(OUT_ACT, 'w'); f_kw = open(OUT_KW, 'w'); f_cli = open(OUT_CLI, 'w')
f_kw.write('poll_start epoch=%d dur=%d\n' % (int(t0), DUR)); f_kw.flush()
print('POLL_START', int(t0), 'dur', DUR, flush=True)

# fqdn start snapshot
fb, _ = mgr('fqdncache', timeout=6)
if fb: open(OUT_FQ_A, 'wb').write(fb)

last_cli = 0; last_fq = 0
npoll = 0; errs = 0
all_dests = {}     # (remote_ip, local) -> [count, first_t, last_t, logtype]
dest_min = {}
kw_hits = 0
remote_ips = {}

while time.time() < end:
    now = time.time()
    body, ip = mgr('active_requests', timeout=4)
    if body is None:
        errs += 1
        time.sleep(0.5); continue
    npoll += 1
    txt = body.decode('utf8', 'replace')
    conns = parse_active(body)
    rec = {'t': round(now, 2), 'n': len(conns), 'c': conns}
    f_act.write(json.dumps(rec, separators=(',', ':')) + '\n')
    if npoll % 20 == 0: f_act.flush()
    for c in conns:
        rem = c[0].split(':')[0]; loc = c[1]
        k = (rem, loc)
        if k not in all_dests:
            all_dests[k] = [0, now, now, c[3]]
        all_dests[k][0] += 1; all_dests[k][2] = now
        if rem not in remote_ips:
            remote_ips[rem] = [0, now]
        remote_ips[rem][0] += 1; remote_ips[rem][1] = now
    hits = scan_kw(txt)
    if hits:
        kw_hits += 1
        f_kw.write('=== t=%d hits=%s\n' % (int(now), ','.join(hits))); f_kw.write(txt[:12000]); f_kw.write('\n'); f_kw.flush()
    if now - last_cli >= 6:
        cb, _ = mgr('client_list', timeout=5)
        if cb:
            ctxt = cb.decode('utf8', 'replace')
            cl = []
            for mm in re.finditer(r'Address: (\S+)\nCurrently established connections: (\d+)', ctxt):
                cl.append([mm.group(1), int(mm.group(2))])
            f_cli.write(json.dumps({'t': round(now, 2), 'cl': cl}, separators=(',', ':')) + '\n'); f_cli.flush()
            if scan_kw(ctxt):
                kw_hits += 1
                f_kw.write('=== t=%d client_list KW\n' % int(now)); f_kw.write(ctxt[:4000]); f_kw.write('\n'); f_kw.flush()
        last_cli = now
    if now - last_fq >= 12:
        fb2, _ = mgr('fqdncache', timeout=6)
        if fb2:
            ftxt = fb2.decode('utf8', 'replace')
            lines = [l for l in ftxt.split('\n') if any(k in l.lower() for k in KW)]
            if lines:
                f_kw.write('=== t=%d fqdn_kw n=%d\n' % (int(now), len(lines)))
                for l in lines[:200]: f_kw.write(l.replace('\t', ' ') + '\n')
                f_kw.flush()
        ib, _ = mgr('ipcache', timeout=6)
        if ib:
            itxt = ib.decode('utf8', 'replace')
            lines = [l for l in itxt.split('\n') if any(k in l.lower() for k in KW)]
            if lines:
                f_kw.write('=== t=%d ipcache_kw n=%d\n' % (int(now), len(lines)))
                for l in lines[:200]: f_kw.write(l.replace('\t', ' ') + '\n')
                f_kw.flush()
        last_fq = now
    # sleep to next tick
    dt = IV - (time.time() - now)
    if dt > 0: time.sleep(dt)

f_act.close(); f_kw.close(); f_cli.close()
fb, _ = mgr('fqdncache', timeout=6)
if fb: open(OUT_FQ_B, 'wb').write(fb)

el = time.time() - t0
lines = []
lines.append('POLL_DONE epoch_start=%d epoch_end=%d dur=%.0fs polls=%d errs=%d kw_hits=%d' % (int(t0), int(time.time()), el, npoll, errs, kw_hits))
lines.append('CLIENTS_SEEN=%d' % len(remote_ips))
for rem, v in sorted(remote_ips.items(), key=lambda x: -x[1][0])[:30]:
    lines.append('CLIENT %s conns=%d first=%d last=%d' % (rem, v[0], int(v[1]), int(v[1])))
lines.append('DEST_PAIRS=%d' % len(all_dests))
for (rem, loc), v in sorted(all_dests.items(), key=lambda x: -x[1][0])[:80]:
    lines.append('DEST %s -> %s n=%d lt=%s' % (rem, loc, v[0], v[3]))
txt = '\n'.join(lines)
open(OUT_SUM, 'w').write(txt)
print(txt[:2000])
print('POLL_DONE saved', OUT_SUM)
