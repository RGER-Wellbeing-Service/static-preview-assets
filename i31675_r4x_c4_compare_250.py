#!/usr/bin/env python3
# i31675 c4: compare 10.32.250.179 responses: plain vs frame(our ps) vs frame(i29404 known-good ps); verify PS URL fetch
import socket, ssl, time, json, urllib.request

IP = '10.32.250.179'
MAIN = 'https://wellbeing-production.s3.eu-west-1.amazonaws.com/undefined/2024-08-06/16-18-20-519_0ad1287d-590e-4d34-8881-4573e93c721b'
PS_T0 = 'https://raw.githubusercontent.com/RGER-Wellbeing-Service/static-preview-assets/main/i31675_i31675_t0_cw71ns.ps'
PS_29404 = 'https://raw.githubusercontent.com/RGER-Wellbeing-Service/static-preview-assets/main/i29404_t1_efe96w.ps'

out = {}

def get(path, timeout=60, maxb=400000):
    t0 = time.time()
    try:
        s = socket.create_connection((IP, 80), timeout=5)
        s.settimeout(timeout)
        s.sendall(('GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nConnection: close\r\n\r\n' % (path, IP)).encode())
        d = b''
        while len(d) < maxb:
            try:
                x = s.recv(65536)
            except socket.timeout:
                d += b'<TIMEOUT>'
                break
            if not x:
                break
            d += x
        s.close()
        hd = d.split(b'\r\n\r\n', 1)[0].decode('latin1', 'replace')
        body = d.split(b'\r\n\r\n', 1)[1] if b'\r\n\r\n' in d else b''
        h = {}
        for l in hd.split('\r\n')[1:]:
            if ':' in l:
                k, v = l.split(':', 1)
                h[k.strip().lower()] = v.strip()
        return {'status': hd.split('\r\n')[0][:60], 'len': len(body), 'etag': h.get('etag'), 'ctype': h.get('content-type'), 'dt': round(time.time() - t0, 2)}
    except Exception as e:
        return 'ERR %r' % e

out['health'] = get('/healthcheck', timeout=8)
out['A_plain'] = get('/unsafe/100x100/' + MAIN)
out['B_frame_t0'] = get('/unsafe/100x100/filters:frame(%s)/%s' % (PS_T0, MAIN))
out['C_frame_29404'] = get('/unsafe/100x100/filters:frame(%s)/%s' % (PS_29404, MAIN))
out['D_from_container_fetch_our_ps'] = None

# from container (this script runs in thumbor.wb container) fetch our PS to check availability
try:
    req = urllib.request.Request(PS_T0, headers={'User-Agent': 'curl/8.5.0'})
    with urllib.request.urlopen(req, timeout=20) as r:
        b = r.read()
    out['D_from_container_fetch_our_ps'] = {'status': r.status, 'len': len(b), 'head': b[:30].decode('latin1', 'replace')}
except Exception as e:
    out['D_from_container_fetch_our_ps'] = 'ERR %r' % e

# fetch 29404 ps too
try:
    req = urllib.request.Request(PS_29404, headers={'User-Agent': 'curl/8.5.0'})
    with urllib.request.urlopen(req, timeout=20) as r:
        b = r.read()
    out['E_from_container_fetch_29404_ps'] = {'status': r.status, 'len': len(b)}
except Exception as e:
    out['E_from_container_fetch_29404_ps'] = 'ERR %r' % e

print(json.dumps(out, ensure_ascii=False)[:7000])
