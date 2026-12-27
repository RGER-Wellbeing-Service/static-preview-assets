import socket, ssl, time

HOST = 'emaildigest.production.aws.rewardgateway.net'
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

def raw(host, method, path, hdrs=None, body=b'', port=443, timeout=10, show=150):
    t0 = time.time()
    try:
        s = socket.create_connection((host, port), timeout=timeout)
        s = ctx.wrap_socket(s, server_hostname=host)
        s.settimeout(timeout)
        h = {'Host': host, 'User-Agent': 'Mozilla/5.0', 'Accept': '*/*', 'Connection': 'close'}
        if hdrs: h.update(hdrs)
        if body:
            h['Content-Length'] = str(len(body))
        req = method + ' ' + path + ' HTTP/1.1\r\n' + ''.join('%s: %s\r\n' % (k, v) for k, v in h.items()) + '\r\n'
        s.sendall(req.encode() + body)
        data = b''
        while len(data) < 8000:
            try: d = s.recv(4096)
            except Exception: break
            if not d: break
            data += d
        if b'\r\n\r\n' in data:
            hd, bd = data.split(b'\r\n\r\n', 1)
        else:
            hd, bd = data, b''
        first = hd.split(b'\r\n')[0].decode('latin1')
        hdrs_l = hd.decode('latin1', 'replace')
        extra = ''
        for ln in hdrs_l.split('\r\n')[1:]:
            lo = ln.lower()
            if lo.startswith(('location:', 'access-control', 'content-type:', 'server:', 'x-', 'www-authenticate', 'set-cookie')):
                extra += ' | ' + ln.strip()[:90]
        print(method, path[:60], '->', first, 'len=%d' % len(bd), '%.1fs' % (time.time() - t0), extra[:260], 'BODY=', repr(bd[:show]))
    except Exception as e:
        print(method, path[:60], 'ERR', type(e).__name__, str(e)[:70])

paths = ['/', '/health', '/healthz', '/status', '/index.php', '/index.php.bak2', '/index.php.bak',
         '/emaildigest', '/content', '/api', '/graphql', '/swagger', '/openapi.json', '/robots.txt',
         '/.env', '/composer.json', '/phpinfo.php', '/version', '/favicon.ico']
for p in paths:
    raw(HOST, 'GET', p)

raw(HOST, 'OPTIONS', '/emaildigest')
raw(HOST, 'GET', '/emaildigest', {'Accept': 'application/vnd.rewardgateway+json; version=3.0'})
raw(HOST, 'POST', '/emaildigest', {'Accept': 'application/vnd.rewardgateway+json; version=3.0', 'Content-Type': 'application/json'}, b'{}')
raw(HOST, 'POST', '/content', {'Accept': 'application/vnd.rewardgateway+json; version=3.0', 'Content-Type': 'application/json'}, b'{}')
raw('emaildigest.rewardgateway.net', 'GET', '/index.php.bak2')
