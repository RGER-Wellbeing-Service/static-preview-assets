import socket, ssl
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

def probe(host, port=443):
    try:
        s = socket.create_connection((host, port), timeout=8)
        if port == 443:
            s = ctx.wrap_socket(s, server_hostname=host)
        s.sendall(('GET / HTTP/1.1\r\nHost: %s\r\nUser-Agent: python-requests/2.31.0\r\nConnection: close\r\n\r\n' % host).encode())
        r = s.recv(1000); s.close()
        h, _, b = r.partition(b'\r\n\r\n')
        ls = h.decode('latin1').split('\r\n')
        code = ls[0].split(' ')[1] if len(ls[0].split(' ')) > 1 else ls[0]
        srv = ''
        for l in ls[1:]:
            if l.lower().startswith('server:'): srv = l.split(':', 1)[1].strip()
        return '%s/%s/%d' % (code, srv, len(b))
    except Exception as e:
        return 'ERR:' + repr(e)[:48]

names = ['api.testing.rewardgateway.net', 'identity.testing.rewardgateway.net',
         'api.staging.rewardgateway.net', 'identity.staging.rewardgateway.net',
         'api.testing.aws.rewardgateway.com', 'identity.testing.aws.rewardgateway.com',
         'api.staging.aws.rewardgateway.com', 'api.staging.aws.rewardgateway.net',
         'api-testing.aws.rewardgateway.net', 'api.test.rewardgateway.net',
         'api.testing.aws.rewardgateway.net.edge.testing.core.rg-cdn.net']
for n in names:
    try:
        ips = sorted(set(x[4][0] for x in socket.getaddrinfo(n, 443, proto=socket.IPPROTO_TCP)))[:3]
    except Exception as e:
        ips = 'NX'
    print(n, '|', ips, '|', probe(n) if ips != 'NX' else '-')
