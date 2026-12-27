import socket, ssl, time

ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

def raw(host, method, path, hdrs=None, body=b'', port=443, timeout=8, maxb=1500):
    try:
        s = socket.create_connection((host, port), timeout=timeout)
        s = ctx.wrap_socket(s, server_hostname=host)
        s.settimeout(timeout)
        h = {'Host': host, 'User-Agent': 'Mozilla/5.0', 'Accept': '*/*', 'Connection': 'close'}
        if hdrs: h.update(hdrs)
        if body: h['Content-Length'] = str(len(body))
        req = method + ' ' + path + ' HTTP/1.1\r\n' + ''.join('%s: %s\r\n' % (k, v) for k, v in h.items()) + '\r\n'
        s.sendall(req.encode() + body)
        data = b''
        while len(data) < maxb:
            try: d = s.recv(4096)
            except Exception: break
            if not d: break
            data += d
        if b'\r\n\r\n' in data: hd, bd = data.split(b'\r\n\r\n', 1)
        else: hd, bd = data, b''
        first = hd.split(b'\r\n')[0].decode('latin1')
        return first, hd.decode('latin1', 'replace'), bd
    except Exception as e:
        return 'ERR ' + type(e).__name__ + ' ' + str(e)[:50], '', b''

def show(host, method, path, hdrs=None, body=b'', **kw):
    st, hd, bd = raw(host, method, path, hdrs, body, **kw)
    if '404 Not Found' in st and b'<center>nginx</center>' in bd:
        print('404', path); return
    keep = []
    for ln in hd.split('\r\n')[1:]:
        lo = ln.lower()
        if lo.startswith(('content-type', 'location', 'access-control', 'x-', 'www-authenticate', 'set-cookie', 'allow', 'cache')):
            keep.append(ln.strip()[:80])
    print('*', method, path[:55], '->', st[:40], 'len=%d' % len(bd), ' ; '.join(keep)[:300])
    if bd: print('   B:', repr(bd[:260]))

H = 'emaildigest.production.aws.rewardgateway.net'
VH = {'Accept': 'application/vnd.rewardgateway+json; version=3.0'}
for p in ['/healthz', '/readyz', '/livez', '/ping', '/metrics', '/info', '/version',
          '/emaildigest', '/emaildigest/', '/content', '/content/emaildigest', '/digest',
          '/api/healthz', '/api/emaildigest', '/api/content', '/internal', '/admin', '/login',
          '/robots.txt', '/.git/HEAD', '/favicon.ico', '/swagger.json', '/openapi.json',
          '/v1/emaildigest', '/v2/emaildigest', '/v3/emaildigest']:
    show(H, 'GET', p)
show(H, 'GET', '/emaildigest', VH)
show(H, 'POST', '/emaildigest', {**VH, 'Content-Type': 'application/json'}, b'{}')
show(H, 'POST', '/content', {**VH, 'Content-Type': 'application/json'}, b'{}')
show(H, 'OPTIONS', '/emaildigest', {'Origin': 'https://manage.rewardgateway.com', 'Access-Control-Request-Method': 'GET', 'Access-Control-Request-Headers': 'impersonate-token,authorization'})
show(H, 'GET', '/emaildigest', {'Origin': 'https://manage.rewardgateway.com'})
show('emaildigest.rewardgateway.net', 'GET', '/healthz')
show('emaildigest.rewardgateway.net', 'GET', '/emaildigest')
show('emaildigest.rewardgateway.net', 'GET', '/index.php.bak2')
