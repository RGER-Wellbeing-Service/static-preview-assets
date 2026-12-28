import socket, time, json, re, sys, os, hashlib

RG = ['52.49.32.208', '63.32.253.39', '52.211.245.58']
TP = ['10.31.169.148', '10.31.221.97', '10.31.242.36']
DUR = int(sys.argv[1]) if len(sys.argv) > 1 else 240
IV = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
OUTDIR = '/tmp/i29199'
os.makedirs(OUTDIR, exist_ok=True)
F_ACT_RG = OUTDIR + '/act_rg.jsonl'
F_ACT_TP = OUTDIR + '/act_tp.jsonl'
F_FQ = OUTDIR + '/fq_digest.jsonl'
F_CT = OUTDIR + '/counters.jsonl'
F_CTR = OUTDIR + '/clients.jsonl'
F_KW = OUTDIR + '/kw.txt'
F_SUM = OUTDIR + '/summary.txt'
KW = ['storedvalue', 'wbiprod', 'dxcrg', 'dxrwg', 'currys', 'smartpay', 'xoxoday', 'tangocard',
      'rewardlink', 'youronlinevouchers', '65.82.130', 'svs', 'firstdata', 'giftcard']

SELF_LOCAL = set(RG + TP)


def mgr(what, pool, timeout=5, maxread=500000):
    """try first ip in pool, fall back to others; return (body, ip)"""
    order = pool
    for ipp in order:
        try:
            s = socket.create_connection((ipp, 80), timeout=3)
            s.settimeout(timeout)
            s.sendall(('GET cache_object://localhost/%s HTTP/1.1\r\nHost: localhost\r\nUser-Agent: Mozilla/5.0\r\nConnection: close\r\n\r\n' % what).encode())
            d = b''
            while True:
                x = s.recv(65536)
                if not x:
                    break
                d += x
                if len(d) > maxread:
                    break
            s.close()
            body = d.split(b'\r\n\r\n', 1)[1] if b'\r\n\r\n' in d else d
            return body, ipp
        except Exception:
            continue
    return None, None


def parse_active(body):
    txt = body.decode('utf8', 'replace')
    out = []
    for m in re.finditer(r'Connection: (0x[0-9a-f]+)(.*?)(?=\nConnection: |\Z)', txt, re.S):
        blk = m.group(2)
        def g(pat):
            mm = re.search(pat, blk)
            return mm.group(1) if mm else ''
        remote = g(r'remote: (\S+)'); local = g(r'local: (\S+)')
        uri = g(r'\nuri (\S+)'); lt = g(r'logType (\S+)')
        if not remote:
            continue
        rip = remote.split(':')[0]
        if rip in SELF_LOCAL and ('cache_object' in uri or local.endswith(':80')):
            continue
        out.append([remote, local, uri, lt])
    return out


def fqdn_lines(body):
    """return dict name -> (ip,col,age) and list of kw lines"""
    d = {}
    kws = []
    for l in body.decode('utf8', 'replace').split('\n'):
        s = l.strip()
        if not s:
            continue
        low = s.lower()
        if any(k in low for k in KW):
            kws.append(s[:200])
        parts = s.split()
        if len(parts) >= 4 and re.match(r'^-?\d+$', parts[1]):
            name = parts[-1]
            d[name] = (parts[0], parts[1], parts[2])
    return d, kws


t0 = time.time(); end = t0 + DUR
f_act_rg = open(F_ACT_RG, 'w'); f_act_tp = open(F_ACT_TP, 'w')
f_fq = open(F_FQ, 'w'); f_ct = open(F_CT, 'w'); f_ctr = open(F_CTR, 'w')
f_kw = open(F_KW, 'w')
f_kw.write('poll_start epoch=%d dur=%d\n' % (int(t0), DUR)); f_kw.flush()

print('POLL_START', int(t0), 'dur', DUR, flush=True)

prev_fq = {'rg': {}, 'tp': {}}
fq_seen_hash = {'rg': '', 'tp': ''}
first_snapshot = {'rg': {}, 'tp': {}}
novel = {}       # (side, remote_ip, local) -> [count, first, last, uri, lt]
baseline_done = False
baseline = {'rg': set(), 'tp': set()}
npoll = 0; errs = 0; kw_hits = 0
last_fq = 0; last_ip = 0; last_ct = 0; last_ctr = 0
clients_seen = {'rg': set(), 'tp': set()}

while time.time() < end:
    now = time.time()
    # --- active_requests every tick for both squids ---
    for side, pool, fh in (('rg', RG, f_act_rg), ('tp', TP, f_act_tp)):
        body, ip = mgr('active_requests', pool, timeout=4)
        if body is None:
            errs += 1
            continue
        conns = parse_active(body)
        rec = {'t': round(now, 2), 'n': len(conns), 'c': conns}
        fh.write(json.dumps(rec, separators=(',', ':')) + '\n')
        txt = body.decode('utf8', 'replace')
        hits = [k for k in KW if k in txt.lower()]
        if hits:
            kw_hits += 1
            f_kw.write('=== t=%d side=%s ACT hits=%s\n' % (int(now), side, ','.join(hits)))
            f_kw.write(txt[:8000] + '\n'); f_kw.flush()
        for c in conns:
            rem_ip = c[0].split(':')[0]
            k = (rem_ip, c[1])
            if k not in novel:
                novel[k] = [0, now, now, c[2], c[3]]
            novel[k][0] += 1; novel[k][2] = now
    f_act_rg.flush(); f_act_tp.flush()
    npoll += 1

    # --- fqdncache every 4s ---
    if now - last_fq >= 4:
        for side, pool in (('rg', RG), ('tp', TP)):
            body, ip = mgr('fqdncache', pool, timeout=8)
            if body is None:
                continue
            d, kws = fqdn_lines(body)
            h = hashlib.md5(body).hexdigest()
            if not first_snapshot[side]:
                first_snapshot[side] = dict((k, v[1]) for k, v in d.items())
            # detect resets / new entries for names in first snapshot or kw names
            resets = []
            newnames = []
            for name, v in d.items():
                if name in prev_fq[side]:
                    old = prev_fq[side][name][1]
                    try:
                        if abs(int(v[1])) + 30 < abs(int(old)):
                            resets.append([name, old, v[1]])
                    except Exception:
                        pass
                elif name not in first_snapshot[side]:
                    newnames.append([name, v[1]])
            # only record when hash changed
            if h != fq_seen_hash[side]:
                fq_seen_hash[side] = h
                f_fq.write(json.dumps({'t': round(now, 2), 'side': side, 'hash': h, 'n': len(d),
                                       'resets': resets[:50], 'newnames': newnames[:80],
                                       'kw': kws[:60]}, separators=(',', ':')) + '\n')
                f_fq.flush()
                if resets or newnames:
                    print('FQ_CHANGE', side, 'resets', resets[:10], 'new', newnames[:10], flush=True, sep=' ', end='\n')
                    f_kw.write('=== t=%d side=%s FQ resets=%s new=%s\n' % (int(now), side, resets[:20], newnames[:20]))
                    f_kw.flush()
            if kws:
                kw_hits += 1
                f_kw.write('=== t=%d side=%s FQ kw=%d\n' % (int(now), side, len(kws)))
                for l in kws[:80]:
                    f_kw.write(l + '\n')
                f_kw.flush()
            prev_fq[side] = d
        last_fq = now

    # ipcache every 10s (only kw lines + hash)
    if now - last_ip >= 10:
        for side, pool in (('rg', RG), ('tp', TP)):
            body, ip = mgr('ipcache', pool, timeout=8)
            if body is None:
                continue
            kws = [l.strip() for l in body.decode('utf8', 'replace').split('\n') if any(k in l.lower() for k in KW)]
            if kws:
                f_kw.write('=== t=%d side=%s IPCACHE kw=%d\n' % (int(now), side, len(kws)))
                for l in kws[:60]:
                    f_kw.write(l[:200] + '\n')
                f_kw.flush()
        last_ip = now

    # counters every 12s
    if now - last_ct >= 12:
        for side, pool in (('rg', RG), ('tp', TP)):
            body, ip = mgr('counters', pool, timeout=6)
            if body is None:
                continue
            d = {}
            for l in body.decode('utf8', 'replace').split('\n'):
                if '=' in l:
                    k, v = l.split('=', 1)
                    d[k.strip()] = v.strip()
            f_ct.write(json.dumps({'t': round(now, 2), 'side': side,
                                   'client_http.requests': d.get('client_http.requests'),
                                   'client_http.hits': d.get('client_http.hits'),
                                   'client_http.errors': d.get('client_http.errors'),
                                   'server.all.requests': d.get('server.all.requests'),
                                   'server.http.requests': d.get('server.http.requests'),
                                   'server.other.requests': d.get('server.other.requests')}, separators=(',', ':')) + '\n')
            f_ct.flush()
        last_ct = now

    # client_list every 15s
    if now - last_ctr >= 15:
        for side, pool in (('rg', RG), ('tp', TP)):
            body, ip = mgr('client_list', pool, timeout=6)
            if body is None:
                continue
            txt = body.decode('utf8', 'replace')
            cl = [[m.group(1), int(m.group(2))] for m in re.finditer(r'Address: (\S+)\nCurrently established connections: (\d+)', txt)]
            for a, _ in cl:
                clients_seen[side].add(a)
            f_ctr.write(json.dumps({'t': round(now, 2), 'side': side, 'cl': cl}, separators=(',', ':')) + '\n')
            f_ctr.flush()
        last_ctr = now

    # baseline: after 20s set baseline of destinations
    if not baseline_done and now - t0 >= 20:
        baseline['rg'] = set(k[0] for k, v in novel.items())  # rough: all seen (not per side); replaced below
        baseline_done = True

    dt = IV - (time.time() - now)
    if dt > 0:
        time.sleep(dt)

f_act_rg.close(); f_act_tp.close(); f_fq.close(); f_ct.close(); f_ctr.close(); f_kw.close()

el = time.time() - t0
lines = []
lines.append('POLL_DONE start=%d end=%d dur=%.0f polls=%d errs=%d kw_hits=%d' % (int(t0), int(time.time()), el, npoll, errs, kw_hits))
lines.append('NOVEL_DESTS (all observed remote ip:port -> local) count=%d' % len(novel))
for (rem_ip, loc), v in sorted(novel.items(), key=lambda x: -x[1][0])[:120]:
    lines.append('DEST %s -> %s n=%d first=%d last=%d uri=%s lt=%s' % (rem_ip, loc, v[0], int(v[1]), int(v[2]), v[3], v[4]))
for side in ('rg', 'tp'):
    for ip in sorted(RG if side == 'rg' else TP):
        pass
lines.append('CLIENTS rg=%s' % sorted(clients_seen['rg'])[:60])
lines.append('CLIENTS tp=%s' % sorted(clients_seen['tp'])[:60])
txt = '\n'.join(lines)
open(F_SUM, 'w').write(txt)
print(txt[:3000])
print('POLL_DONE saved', F_SUM)
