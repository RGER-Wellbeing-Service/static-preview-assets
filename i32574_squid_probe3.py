#!/usr/bin/env python3
# i32574 probe3: squid config page + fixed rev + pages + long active sampling + squid task managers + container IP
import socket, re, time, os, subprocess

IPS = ['10.31.169.148', '10.31.221.97', '10.31.242.36']
PRIMARY = '10.31.169.148'
SQTASKS = ['10.32.11.174', '10.32.21.234']

def mgr(ip, what, timeout=8, maxread=800000):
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
    out = []; cur = None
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
    print('== PROBE3 t=%d' % int(time.time()), flush=True)
    try:
        print('SELF:', subprocess.check_output(['hostname', '-I']).decode().strip()[:100], '|', subprocess.check_output(['sh', '-c', 'ip -4 addr 2>/dev/null | tr "\\n" " " | cut -c1-300']).decode()[:300], flush=True)
    except Exception as e:
        print('SELFERR', repr(e)[:100], flush=True)

    # 1. config page
    d = mgr(PRIMARY, 'config', timeout=10)
    t = body(d)
    print('CONFIG %s len=%d' % (fl(d), len(t)), flush=True)
    lines = t.split('\n')
    key = [l for l in lines if re.search(r'storedvalue|10\.31\.|10\.32\.|cache_peer|acl |login|passw|auth|http_access|never_direct|always_direct|proxy_auth|logformat|access_log', l, re.I)]
    print('CONFIG_KEY n=%d' % len(key), flush=True)
    for l in key[:40]:
        print('  CFG', l.strip()[:220], flush=True)

    # 2. fqdncache header + rev
    d = mgr(PRIMARY, 'fqdncache', timeout=12)
    ft = body(d)
    f_lines = ft.split('\n')
    rev = [x.strip() for x in f_lines if x.strip() and ('10-32-' in x or '10.32.' in x.split()[-1])]
    print('FQDN_REV n=%d' % len(rev), flush=True)
    for x in rev[:6]:
        print('  REVRAW', x[:200], flush=True)

    # 3. other pages
    for pg in ['5min', 'netdb', 'log_status', 'dns']:
        d = mgr(PRIMARY, pg, timeout=8)
        t = body(d)
        print('PG %s %s len=%d: %s' % (pg, fl(d), len(t), re.sub(r'\s+', ' ', t[:170])), flush=True)

    # 4. long active sampling ~65s
    agg = {}; svhits = []; t0 = time.time(); rounds = 0
    while time.time() - t0 < 65:
        d = mgr(PRIMARY, 'active_requests', timeout=6)
        for (src, uri) in parse_active(body(d)):
            if uri.startswith('cache_object'):
                continue
            dest = uri.split('/')[0]
            agg[(src, dest)] = agg.get((src, dest), 0) + 1
            if dest.startswith('65.82.130.'):
                svhits.append('%s->%s@%d' % (src, dest, int(time.time() - t0)))
        rounds += 1
        time.sleep(1.2)
    print('ACT3 rounds=%d pairs=%d svhits=%d %s' % (rounds, len(agg), len(svhits), ','.join(svhits[:20])), flush=True)
    bysrc = {}
    for (src, dest), c in agg.items():
        bysrc.setdefault(src, []).append((c, dest))
    for src, lst in sorted(bysrc.items(), key=lambda kv: -sum(c for c, _ in kv[1]))[:12]:
        lst.sort(reverse=True); tot = sum(c for c, _ in lst)
        print('  SRC %s tot=%d n=%d top=%s' % (src, tot, len(lst), ' '.join('%s:%d' % (d, c) for c, d in lst[:3])), flush=True)

    # 5. squid task managers client_list
    for ip in SQTASKS:
        d = mgr(ip, 'client_list')
        cl = parse_clients(body(d))
        print('SQCL %s %s n=%d: %s' % (ip, fl(d), len(cl), ' '.join('%s:%d' % (c['ip'], c['http']) for c in cl[:30])[:700]), flush=True)

    print('DONE', flush=True)

if __name__ == '__main__':
    main()
