#!/usr/bin/env python3
# i32321 phase A: thumbor.wb container egress -> devdav/certdav/qadav reachability + baseline HTTP
import socket, ssl, struct, time, subprocess, hashlib

T0 = time.time()
def left(): return 150 - (time.time() - T0)
def out(*a): print(*a, flush=True)

try: out('RESOLV', open('/etc/resolv.conf').read().replace('\n', ' ')[:120])
except Exception as e: out('RESOLV_ERR', repr(e)[:50])
try: out('HOSTIP', subprocess.run(['hostname', '-I'], capture_output=True, timeout=5).stdout.decode().strip()[:60])
except Exception: pass
try:
    r = subprocess.run(['curl', '-sS', '-m', '8', 'https://api.ipify.org'], capture_output=True, timeout=12)
    out('EGRESS_IP', r.stdout.decode(errors='replace').strip()[:50], 'rc=%d' % r.returncode)
except Exception as e: out('EGRESS_ERR', repr(e)[:60])

HOSTS = {'devdav.storedvalue.com': '65.82.130.242',
         'certdav.storedvalue.com': '65.82.130.76',
         'qadav.storedvalue.com': '65.82.130.241',
         'dav.storedvalue.com': '65.82.130.75'}
for n, ip in HOSTS.items():
    try:
        ips = sorted(set(a[4][0] for a in socket.getaddrinfo(n, 80, socket.AF_INET)))
        out('GAI|%s|%s' % (n, ','.join(ips)[:80]))
    except Exception as e:
        out('GAI|%s|ERR %s' % (n, str(e)[:30]))

def tcp(ip, port, timeout=3):
    s = socket.socket(); s.settimeout(timeout)
    t = time.time(); r = s.connect_ex((ip, port)); dt = int((time.time()-t)*1000)
    s.close(); return r, dt

def cert_info(s):
    try:
        der = s.getpeercert(binary_form=True) or b''
        cn = ''
        for k, v in (s.getpeercert() or {}).get('subject', ()):
            if k == 'commonName': cn = v
        return 'cert=%s,cn=%s' % (hashlib.sha256(der).hexdigest()[:10], cn[:40])
    except Exception as e:
        return 'cert=ERR'

def req(ip, port, host, method='GET', path='/', tls=False, extra='', body=None, timeout=8):
    try:
        s = socket.socket(); s.settimeout(timeout); s.connect((ip, port))
        ci = ''
        if tls:
            ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
            s = ctx.wrap_socket(s, server_hostname=host)
            ci = cert_info(s)
        b = b''
        if body is not None:
            b = b'Content-Length: %d\r\n' % len(body)
        r = ('%s %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64)\r\nAccept: */*\r\n%s%sConnection: close\r\n\r\n'
             % (method, path, host, extra, b.decode())).encode() + (body or b'')
        s.sendall(r)
        data = b''
        while len(data) < 900:
            try: c = s.recv(900 - len(data))
            except socket.timeout: break
            if not c: break
            data += c
        s.close()
        if not data: return 'rlen=0 %s' % ci
        txt = data.decode('latin1', 'replace').replace('\r', '')
        first = txt.split('\n', 1)[0][:60]
        low = txt.lower()
        srv = ''
        for ln in txt.split('\n'):
            if ln.lower().startswith('server:') or ln.lower().startswith('www-authenticate:') or ln.lower().startswith('allow:') or ln.lower().startswith('dav:'):
                srv += '|' + ln.strip()[:50]
        bodytxt = txt.split('\n\n', 1)[1][:90].replace('\n', ' ').replace('\t', ' ') if '\n\n' in txt else ''
        return 'r=%d len=%d %s %s :: %s :: %s' % (0, len(data), first, ci, srv[:130], bodytxt[:80])
    except Exception as e:
        return 'ERR %r' % (str(e)[:70],)

for n, ip in HOSTS.items():
    ports = {}
    for p in (80, 443, 8080, 8443):
        r, dt = tcp(ip, p)
        ports[p] = (r, dt)
    out('TCP|%s|%s|%s' % (ip, n, ' '.join('%d=%s' % (p, 'OK' if v[0] == 0 else v[0]) for p, v in ports.items())))
    for p, tls in ((80, False), (443, True), (8080, False)):
        if ports[p][0] != 0: continue
        if left() < 20: out('TIMEUP'); break
        out('GET |%s:%d|%s|%s' % (ip, p, n, req(ip, p, n, 'GET', '/', tls)[:280]))
        out('OPT |%s:%d|%s|%s' % (ip, p, n, req(ip, p, n, 'OPTIONS', '/', tls)[:280]))
out('DONE', int(time.time() - T0))
