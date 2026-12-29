#!/usr/bin/env python3
# i31589 r4: thumbor config + result-storage code + local redis structure (poisoning feasibility)
import os, subprocess, json, socket, ssl, sys

def sh(c, t=20):
    try:
        return subprocess.run(c, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=t).stdout.decode('utf8', 'replace')
    except Exception as e:
        return 'ERR ' + repr(e)

print('== conf ==', flush=True)
conf = sh("grep -v '^#' /app/thumbor.conf | grep -v '^\\s*$' | head -120")
print(conf[:3000], flush=True)

print('== thumbor path ==', flush=True)
print(sh("python3 -c 'import thumbor; print(thumbor.__file__)' 2>&1; ls /app | head -30").strip()[:500], flush=True)

print('== result storage code ==', flush=True)
f = sh("find / -name result_storage.py -not -path '*/proc/*' 2>/dev/null | head -3").strip().split('\n')
print('FILES', f, flush=True)
for p in f[:2]:
    s = sh("sed -n 1,200p %s 2>/dev/null | grep -n -E 'def |key|result|prefix|unsafe|RESULT_STORAGE|redis|STORAGE' | head -60" % p)
    print('---', p, '\n', s[:2500], flush=True)

print('== redis local structure ==', flush=True)
def tcp(ip, port):
    s = socket.create_connection((ip, port), timeout=4); s.settimeout(6); return s
try:
    s = tcp('172.16.1.46', 6379)
    s.sendall(b'INFO keyspace\r\n'); print('KS', repr(s.recv(2000)[:500]), flush=True)
    s.sendall(b'DBSIZE\r\n'); print('DBSIZE', repr(s.recv(200)[:100]), flush=True)
    # count categories
    s.sendall(b'SCAN 0 COUNT 1000\r\n')
    import re
    buf = b''
    # simple read
    def readline():
        global buf
    # just use python resp
    from types import SimpleNamespace
    outkeys = []
    cursor = '0'
    # use inline scan loops with naive bulk parse
    for i in range(3):
        s.sendall(('SCAN %s COUNT 1000\r\n' % cursor).encode())
        import time
        time.sleep(0.4)
        d = s.recv(200000)
        # crude parse: just capture cursor and bulk strings
        m = re.findall(rb'\$(?:\d+)\r\n([^\r]*)\r\n', d)
        # first bulk is cursor
        if not m: break
        cursor = m[0].decode()
        for k in m[1:]:
            outkeys.append(k.decode('utf8', 'replace'))
        if cursor == '0': break
    from collections import Counter
    cats = Counter(k.split(':')[0] + ':' + (k.split('/')[1] if '/' in k else '') for k in outkeys)
    print('SCANNED', len(outkeys), 'CATS', dict(cats.most_common(8)), flush=True)
    print('SAMPLE', outkeys[:5], flush=True)
    # TTL on 3 keys
    for k in outkeys[:3]:
        s.sendall(('TTL %s\r\n' % k).encode()); import time; time.sleep(0.2)
        print('TTL', k[:80], '->', repr(s.recv(100)[:40]), flush=True)
    s.close()
except Exception as e:
    print('REDIS_ERR', repr(e), flush=True)

print('== processes ==', flush=True)
print(sh("ps auxww | grep -i -E 'thumbor|redis|nginx' | grep -v grep | head -10").strip()[:1200], flush=True)
print(sh("(ss -ltnp 2>/dev/null || cat /proc/net/tcp) | head -20").strip()[:1200], flush=True)
