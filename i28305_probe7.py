import socket, ssl, time
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

def req(host, path, method='GET', body=None, timeout=8):
    try:
        s = socket.create_connection((host, 443), timeout=timeout)
        s = ctx.wrap_socket(s, server_hostname=host)
        b = body or b''
        hdr = ('%s %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: python-requests/2.31.0\r\nContent-Type: application/json\r\nContent-Length: %d\r\nConnection: close\r\n\r\n' % (method, path, host, len(b)))
        s.sendall(hdr.encode() + b)
        r = s.recv(1500); s.close()
        h, _, bd = r.partition(b'\r\n\r\n')
        ls = h.decode('latin1').split('\r\n')
        code = ls[0].split(' ')[1] if len(ls[0].split(' ')) > 1 else ls[0]
        srv = ''
        for l in ls[1:]:
            if l.lower().startswith('server:'): srv = l.split(':', 1)[1].strip()
        return '%s/%s/%d' % (code, srv, len(bd))
    except Exception as e:
        return 'EXC:' + repr(e)[:30]

paths = ['/health', '/healthz', '/ping', '/status', '/version', '/robots.txt', '/openapi.json', '/swagger.json',
         '/swagger', '/docs', '/api-docs', '/graphql', '/v3', '/v3/retailmeta/suppliers', '/scheme', '/user/me',
         '/helpers/lookup-client', '/.well-known/security.txt', '/auth/access_token', '/access_token']
for h in ['api.testing.aws.rewardgateway.net', 'identity.testing.aws.rewardgateway.net']:
    print('###', h)
    for p in paths:
        print(p, req(h, p))
print('### POST auth (api.testing)')
b = b'{"grant_type":"partner","client_id":"e4d291779a69fc2844db37dd30f463ec","client_secret":"200682950fbf2391c02301865b921d35","partner_id":179}'
print('POST /auth/access_token', req('api.testing.aws.rewardgateway.net', '/auth/access_token', 'POST', b))
print('POST identity/access_token', req('identity.testing.aws.rewardgateway.net', '/access_token', 'POST', b))
