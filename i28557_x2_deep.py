import socket, ssl, tempfile, os

IPS = ['54.73.131.134', '54.220.210.235', '52.48.213.89']
RX = 'xexec-redirects.production.core.rg-cdn.net'

def req(ip, host, path='/', method='GET', t=4.0, mx=2500, hdrs=None):
    try:
        s = socket.create_connection((ip, 443), timeout=t); s.settimeout(t)
        cs = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); cs.check_hostname = False; cs.verify_mode = ssl.CERT_NONE
        s = cs.wrap_socket(s, server_hostname=host)
        hs = 'Host: %s\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\n' % host
        if hdrs: hs += hdrs
        s.sendall(('%s %s HTTP/1.1\r\n%sConnection: close\r\n\r\n' % (method, path, hs)).encode())
        d = b''
        while len(d) < mx:
            try: x = s.recv(4096)
            except Exception: break
            if not x: break
            d += x
        s.close()
        head, _, body = d.partition(b'\r\n\r\n')
        lines = head.decode('latin1', 'replace').split('\r\n')
        st = (lines[0] if lines else 'EMPTY')
        h = {}
        for l in lines[1:]:
            if ':' in l:
                k, v = l.split(':', 1); h[k.strip().lower()] = v.strip()
        return st, h, body
    except Exception as e:
        return 'ERR %s' % type(e).__name__, {}, b''

def certsan(ip, host):
    try:
        s = socket.create_connection((ip, 443), timeout=4); s.settimeout(4)
        cs = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); cs.check_hostname = False; cs.verify_mode = ssl.CERT_NONE
        s = cs.wrap_socket(s, server_hostname=host)
        der = s.getpeercert(binary_form=True); s.close()
        pem = ssl.DER_cert_to_PEM_cert(der)
        fn = '/tmp/c_%s.pem' % host.split('.')[0]
        open(fn, 'w').write(pem)
        c = ssl._ssl._test_decode_cert(fn)
        cn = ''
        for r in c.get('subject', ()):
            for k, v in r:
                if k == 'commonName': cn = v
        sans = [v for (k, v) in c.get('subjectAltName', ()) if k == 'DNS']
        return 'cn=%s n=%d %s' % (cn, len(sans), sans[:40])
    except Exception as e:
        return 'ERR %s %s' % (type(e).__name__, str(e)[:60])

print('== CERT')
print('CERT rx', certsan('52.48.213.89', RX))
print('CERT xexec', certsan('52.48.213.89', 'xexec.com'))

print('== PATHS rx')
PATHS = ['/healthz', '/health', '/readyz', '/status', '/version', '/metrics', '/robots.txt', '/favicon.ico',
         '/.env', '/.git/HEAD', '/openapi.json', '/swagger', '/docs', '/api', '/api/healthz', '/api/v1',
         '/v1', '/redirect', '/r', '/go', '/link', '/out', '/track', '/click', '/redirects', '/xexec',
         '/xexec-redirects', '/redirect/healthz', '/r/healthz', '/api/redirect', '/api/v1/redirect',
         '/redirects/healthz', '/oauth2/authorize', '/authorize', '/login', '/callback', '/ping', '/info']
cnt = {}; odd = []
for p in PATHS:
    st, h, body = req('52.48.213.89', RX, p)
    k = st[:26]; cnt[k] = cnt.get(k, 0) + 1
    if '500' not in st:
        odd.append('%s|%s|loc=%s|%s' % (p, st[:26], h.get('location', '')[:70], body[:90].decode('utf8', 'replace').replace('\n', ' ')))
print('PATHSTAT', cnt)
for o in odd: print('ODDP', o)

print('== QPARAMS rx')
Q = ['/?url=https://example.com', '/?redirect=https://example.com', '/?to=https://example.com',
     '/?target=https://example.com', '/?u=https://example.com', '/?dest=https://example.com',
     '/?next=https://example.com', '/?path=https://example.com', '/?nexturl=https://example.com',
     '/?returnUrl=https://example.com', '/?link=https://example.com', '/?redirect_uri=https://example.com',
     '/r?url=https://example.com', '/redirect?url=https://example.com', '/go?url=https://example.com',
     '/out?url=https://example.com', '/?url=http://169.254.169.254/latest/meta-data/',
     '/?url=//example.com', '/?url=http://127.0.0.1:80/', '/?url=https://xexec.com/']
qd = []; lens = {}
for q in Q:
    st, h, body = req('52.48.213.89', RX, q)
    k = (st[:20], len(body)); lens[k] = lens.get(k, 0) + 1
    if len(body) != 170 or '500' not in st:
        qd.append('%s => %s loc=%s len=%d %s' % (q, st[:24], h.get('location', '')[:60], len(body), body[:100].decode('utf8', 'replace').replace('\n', ' ')))
print('QLENS', lens)
for o in qd: print('QD', o)

print('== HOST xexec.com paths/queries (301 loc?)')
for p in ['/', '/somepath', '/uk', '/login', '/redirect?url=https://example.com', '/r?url=https://example.com',
          '/?url=https://example.com', '/?redirect=https://example.com', '//evil.com', '/%2f%2fevil.com',
          '/https://evil.com', '/@evil.com', '/?next=https://evil.com']:
    st, h, body = req('52.48.213.89', 'xexec.com', p)
    print('X', p, '=>', st[:26], 'loc=' + h.get('location', '')[:90])

print('== HOST variations')
for hh in ['redirects.xexec.com', 'links.xexec.com', 'go.xexec.com', 'redirect.xexec.com', 'link.xexec.com',
           'r.xexec.com', 'email.xexec.com', 'www.xexec.co.uk', 'xexec.co.uk', 'www.onealliancegem.co.uk',
           'onealliancegem.com', 'www.onealliancegem.com', 'r.onealliancegem.co.uk', 'xexec-redirects',
           'localhost', 'default']:
    st, h, body = req('52.48.213.89', hh, '/')
    print('V', hh, '=>', st[:26], 'loc=' + h.get('location', '')[:80], 'len=%d' % len(body))

print('== METHODS/HEADERS rx')
ip = '52.48.213.89'
for m in ['GET', 'HEAD', 'OPTIONS', 'POST']:
    st, h, body = req(ip, RX, '/', method=m)
    print('M', m, st[:30], 'len=%d' % len(body), 'allow=' + h.get('allow', ''), 'srv=' + h.get('server', ''))
st, h, body = req(ip, RX, '/')
print('HDRS500', h)
print('DONE')
