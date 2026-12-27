import socket, ssl, time
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
SUF = '.testing.aws.rewardgateway.net'
names = ['api', 'identity', 'admin', 'app', 'app2app', 'docs', 'auth', 'accounts', 'manage', 'login', 'sso',
         'retailmeta', 'smartpay', 'rewards', 'wellbeing', 'partner', 'static', 'ugc', 'cdn', 'www', 'pay',
         'api-v3', 'gateway', 'staging', 'test', 'dev', 'internal', 'backend', 'graphql', 'portal']

def probe(host, port=443):
    try:
        t0 = time.time()
        s = socket.create_connection((host, port), timeout=8)
        s = ctx.wrap_socket(s, server_hostname=host)
        s.sendall(('GET / HTTP/1.1\r\nHost: %s\r\nUser-Agent: python-requests/2.31.0\r\nConnection: close\r\n\r\n' % host).encode())
        b = s.recv(1200); s.close()
        h, _, body = b.partition(b'\r\n\r\n')
        ls = h.decode('latin1').split('\r\n')
        code = ls[0].split(' ')[1] if len(ls[0].split(' ')) > 1 else ls[0]
        srv = ''
        for l in ls[1:]:
            if l.lower().startswith('server:'): srv = l.split(':', 1)[1].strip()
        return code, srv, len(body), round(time.time()-t0, 1)
    except Exception as e:
        return 'EXC', repr(e)[:50], 0, 0

base = probe('testing.aws.rewardgateway.net')
print('ROOT', base)
for n in names:
    r = probe(n + SUF)
    print(n, '->', r[0], r[1], r[2], r[3])
