#!/usr/bin/env python3
# i32574 probe5: map internal 10.32.x hosts to hostnames via squid ipcache
import socket, re, time

PRIMARY = '10.31.169.148'

def mgr(what, timeout=10, maxread=800000):
    try:
        s = socket.create_connection((PRIMARY, 80), timeout=3)
        s.settimeout(timeout)
        s.sendall(('GET cache_object://localhost/%s HTTP/1.1\r\nHost: localhost\r\nUser-Agent: Mozilla/5.0\r\nConnection: close\r\n\r\n' % what).encode())
        d = b''
        while True:
            x = s.recv(65536)
            if not x: break
            d += x
            if len(d) > maxread: break
        s.close()
        return d
    except Exception as e:
        return ('ERR %r' % e).encode()

def body(d):
    i = d.find(b'\r\n\r\n')
    return (d[i + 4:] if i >= 0 else d).decode('utf8', 'replace')

def main():
    print('== PROBE5 ipcache', flush=True)
    t = body(mgr('ipcache'))
    print('LEN', len(t), flush=True)
    lines = t.split('\n')
    # show 6 raw lines to inspect format
    print('SAMPLE:')
    for l in lines[8:14]:
        print('  RAW|' + l[:180], flush=True)
    # find lines containing internal 10.32
    hits = [l.strip() for l in lines if '10.32.' in l or '10-32-' in l]
    print('INT_HITS n=%d' % len(hits), flush=True)
    for l in hits[:60]:
        print('  INT|' + l[:200], flush=True)
    # also any hostname with storedvalue
    sv = [l.strip() for l in lines if 'storedvalue' in l.lower()]
    print('SV n=%d' % len(sv), flush=True)
    for l in sv[:10]:
        print('  SV|' + l[:200], flush=True)
    print('DONE', flush=True)

if __name__ == '__main__':
    main()
