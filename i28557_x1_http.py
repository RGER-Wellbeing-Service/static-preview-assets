import socket, ssl, time

IPS = ['54.73.131.134', '54.220.210.235', '52.48.213.89']
HOSTS = [
    'xexec-redirects.production.core.rg-cdn.net',
    'rg-xexec-redirects.production.core.rg-cdn.net',
    'www.rg-xexec-redirects.production.core.rg-cdn.net',
    'xexec.com',
    'www.xexec.com',
    'onealliancegem.co.uk',
    'www.onealliancegem.co.uk',
]

def req(ip, host, path='/', method='GET', t=4.0, mx=3000, hdrs=None):
    try:
        s = socket.create_connection((ip, 443), timeout=t); s.settimeout(t)
        cs = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); cs.check_hostname = False; cs.verify_mode = ssl.CERT_NONE
        s = cs.wrap_socket(s, server_hostname=host)
        hs = 'Host: %s\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\n' % host
        if hdrs: hs += hdrs
        if method != 'HEAD':
            s.sendall(('%s %s HTTP/1.1\r\n%sConnection: close\r\n\r\n' % (method, path, hs)).encode())
        else:
            s.sendall(('HEAD %s HTTP/1.1\r\n%sConnection: close\r\n\r\n' % (path, hs)).encode())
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
        return 'ERR %s %s' % (type(e).__name__, str(e)[:50]), {}, b''

def certinfo(ip, host, t=4.0):
    try:
        s = socket.create_connection((ip, 443), timeout=t); s.settimeout(t)
        cs = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); cs.check_hostname = False; cs.verify_mode = ssl.CERT_NONE
        s = cs.wrap_socket(s, server_hostname=host)
        c = s.getpeercert()
        s.close()
        cn = ''
        for r in c.get('subject', ()):
            for k, v in r:
                if k == 'commonName': cn = v
        sans = [v for (k, v) in c.get('subjectAltName', ()) if k == 'DNS']
        rel = [x for x in sans if any(w in x.lower() for w in ('xexec', 'onealliance', 'rg-cdn', 'rewardgateway'))]
        return 'cn=%s nSAN=%d rel=%s' % (cn, len(sans), rel[:25])
    except Exception as e:
        return 'ERR %s %s' % (type(e).__name__, str(e)[:60])

print('== CERT')
for ip in IPS[:2]:
    print('C', ip, 'xexec-redirects:', certinfo(ip, HOSTS[0]))
    print('C', ip, 'xexec.com:', certinfo(ip, 'xexec.com'))
    print('C', ip, 'onealliancegem:', certinfo(ip, 'onealliancegem.co.uk'))

print('== HOSTxIP /')
for host in HOSTS:
    for ip in IPS[:2] if host in HOSTS[3:] else IPS:
        st, h, body = req(ip, host, '/')
        bt = body[:120].decode('utf8', 'replace').replace('\r', ' ').replace('\n', ' ')
        print('H %s %s | %s | srv=%s loc=%s ct=%s len=%s | %s' % (
            host[:22], ip, st[:34], h.get('server', '')[:20], h.get('location', '')[:60],
            h.get('content-type', '')[:30], len(body), bt[:110]))

print('== PATHS (Host xexec-redirects, ip 52.48.213.89)')
host = HOSTS[0]
PATHS = ['/healthz', '/health', '/readyz', '/status', '/version', '/metrics', '/robots.txt', '/favicon.ico',
         '/.env', '/.git/HEAD', '/openapi.json', '/swagger', '/docs', '/api', '/api/healthz', '/api/v1',
         '/v1', '/redirect', '/r', '/go', '/link', '/out', '/track', '/click', '/redirects', '/xexec',
         '/xexec-redirects', '/redirect/healthz', '/r/healthz', '/api/redirect', '/api/v1/redirect',
         '/redirects/healthz', '/oauth2/authorize', '/authorize', '/login', '/callback', '/ping', '/info']
cnt = {}
odd = []
for p in PATHS:
    st, h, body = req('52.48.213.89', host, p)
    key = st[:30]
    cnt[key] = cnt.get(key, 0) + 1
    if '500' not in st:
        odd.append((p, st[:30], h.get('location', '')[:80], body[:150].decode('utf8', 'replace').replace('\n', ' ')))
print('PATHSTAT', cnt)
for o in odd:
    print('ODDPATH', o)

print('== QPARAMS (Host xexec-redirects, ip 52.48.213.89)')
Q = ['/?url=https://example.com', '/?redirect=https://example.com', '/?to=https://example.com',
     '/?target=https://example.com', '/?u=https://example.com', '/?dest=https://example.com',
     '/?next=https://example.com', '/?path=https://example.com', '/?nexturl=https://example.com',
     '/?returnUrl=https://example.com', '/?link=https://example.com', '/?redirect_uri=https://example.com',
     '/r?url=https://example.com', '/redirect?url=https://example.com', '/go?url=https://example.com',
     '/out?url=https://example.com', '/?url=http://169.254.169.254/latest/meta-data/',
     '/?url=//example.com', '/?url=http://127.0.0.1:80/', '/?url=https://xexec.com/']
qo = []
for q in Q:
    st, h, body = req('52.48.213.89', host, q)
    if '500' not in st or len(body) != 155:
        qo.append((q, st[:30], h.get('location', '')[:80], len(body), body[:120].decode('utf8', 'replace').replace('\n', ' ')))
print('QDIFF', len(qo))
for o in qo:
    print('Q', o)

print('== METHODS / HEADERS')
for m in ['GET', 'HEAD', 'OPTIONS', 'POST', 'PUT']:
    ip = '52.48.213.89'
    st, h, body = req(ip, host, '/', method=m)
    print('M', m, st[:34], 'len=%d' % len(body), 'allow=' + h.get('allow', ''), 'srv=' + h.get('server', ''))
st, h, body = req(ip, host, '/?url=https://example.com')
print('HDRS-500', h)
print('BODY500-LEN', len(body), repr(body[:300]))
print('DONE')
