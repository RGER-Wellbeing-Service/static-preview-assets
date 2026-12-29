#!/usr/bin/env python3
# i32574 probe2: squid menu + fqdncache columns + long active sampling + squid task managers + container env
import socket, re, time, os

IPS = ['10.31.169.148', '10.31.221.97', '10.31.242.36']
PRIMARY = '10.31.169.148'
SQTASKS = ['10.32.11.174', '10.32.21.234']

def mgr(ip, what, timeout=8, maxread=600000):
    try:
        s = socket.create_connection((ip, 80), timeout=3)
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
        return d
    except Exception as e:
        return ('ERR %r' % e).encode()

def fl(d):
    return d.split(b'\r\n', 1)[0][:80].decode('latin1', 'replace')

def body(d):
    i = d.find(b'\r\n\r\n')
    return (d[i + 4:] if i >= 0 else d).decode('utf8', 'replace')

def parse_clients(txt):
    out = []
    cur = None
    for line in txt.split('\n'):
        line = line.rstrip()
        m = re.match(r'Address:\s*(\S+)', line)
        if m:
            cur = {'ip': m.group(1), 'conns': 0, 'http': 0, 'dist': {}}
            out.append(cur); continue
        if cur is None: continue
        m = re.match(r'Currently established connections:\s*(\d+)', line)
        if m: cur['conns'] = int(m.group(1)); continue
        m = re.match(r'\s*HTTP Requests\s+(\d+)', line)
        if m: cur['http'] = int(m.group(1)); continue
        m = re.match(r'\s+(\S+)\s+(\d+)\s+(\d+)%', line)
        if m: cur['dist'][m.group(1)] = int(m.group(2))
    return out

def parse_active(txt):
    res = []
    for b in txt.split('Connection:'):
        m = re.search(r'remote:\s*([0-9.]+):\d+', b)
        u = re.search(r'uri[:\s]+([^\s]+)', b)
        if m:
            res.append((m.group(1), u.group(1) if u else ''))
    return res

def main():
    print('== PROBE2 t=%d' % int(time.time()), flush=True)

    # 0. container env (proxy + aws var names only)
    env = {k: v for k, v in os.environ.items() if 'PROXY' in k.upper() or k.upper().startswith('AWS')}
    print('ENV:', str({k: (v[:60] if 'SECRET' not in k.upper() and 'TOKEN' not in k.upper() else '***') for k, v in env.items()})[:400], flush=True)
    try:
        print('ENV_NAMES:', ','.join(sorted(os.environ.keys()))[:300], flush=True)
    except Exception:
        pass

    # 1. menu names only
    d = mgr(PRIMARY, 'menu')
    t = body(d)
    names = []
    for line in t.split('\n'):
        s = line.strip()
        if not s: continue
        nm = s.split()[0] if s.split() else ''
        if re.match(r'^[a-z][a-z0-9_]+$', nm):
            names.append(nm)
    print('MENU(%s) n=%d: %s' % (fl(d), len(names), ','.join(names)[:1000]), flush=True)

    # 2. fqdncache raw sample + storedvalue raw lines
    d = mgr(PRIMARY, 'fqdncache', timeout=12)
    ft = body(d)
    fl_ = ft.split('\n')
    print('FQDN_HEAD:', ' ## '.join(x.strip() for x in fl_[:6])[:500], flush=True)
    sv = [x.strip() for x in fl_ if 'storedvalue' in x.lower()]
    print('FQDN_SV n=%d' % len(sv), flush=True)
    for x in sv[:2]:
        print('  SVRAW:', x[:200], flush=True)
    # any 10.32 reverse
    rev = [x.strip() for x in fl_ if '10-32-' in x or '10.32.' in x.split()[-1] if x.strip()]
    for x in rev[:3]:
        print('  REVRAW:', x[:200], flush=True)

    # 3. other manager pages
    for pg in ['5min', 'netdb', 'log_status', 'dns']:
        d = mgr(PRIMARY, pg, timeout=8)
        t = body(d)
        print('PG %s %s len=%d: %s' % (pg, fl(d), len(t), re.sub(r'\s+', ' ', t[:180])), flush=True)

    # 4. long active sampling ~70s
    agg = {}
    svhits = []
    t0 = time.time()
    rounds = 0
    while time.time() - t0 < 70:
        d = mgr(PRIMARY, 'active_requests', timeout=6)
        for (src, uri) in parse_active(body(d)):
            if uri.startswith('cache_object'):
                continue
            dest = uri.split('/')[0]
            key = (src, dest)
            agg[key] = agg.get(key, 0) + 1
            if dest.startswith('65.82.130.'):
                svhits.append('%s->%s@%d' % (src, dest, int(time.time() - t0)))
        rounds += 1
        time.sleep(1.2)
    print('ACT2 rounds=%d pairs=%d svhits=%d %s' % (rounds, len(agg), len(svhits), ','.join(svhits[:20])), flush=True)
    bysrc = {}
    for (src, dest), c in agg.items():
        bysrc.setdefault(src, []).append((c, dest))
    for src, lst in sorted(bysrc.items(), key=lambda kv: -sum(c for c, _ in kv[1]))[:12]:
        lst.sort(reverse=True)
        tot = sum(c for c, _ in lst)
        print('  SRC %s tot=%d n=%d top=%s' % (src, tot, len(lst), ' '.join('%s:%d' % (d, c) for c, d in lst[:3])), flush=True)

    # 5. squid task managers client_list (compact)
    for ip in SQTASKS:
        d = mgr(ip, 'client_list')
        cl = parse_clients(body(d))
        print('SQCL %s %s n=%d: %s' % (ip, fl(d), len(cl), ' '.join('%s:%d' % (c['ip'], c['http']) for c in cl[:30])[:700]), flush=True)

    print('DONE', flush=True)

if __name__ == '__main__':
    main()
