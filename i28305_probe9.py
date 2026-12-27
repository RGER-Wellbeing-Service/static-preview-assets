import socket, ssl, subprocess
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

def probe(host, path='/', port=443, method='GET', body=None):
    try:
        s = socket.create_connection((host, port), timeout=8)
        if port == 443:
            s = ctx.wrap_socket(s, server_hostname=host)
        b = body or b''
        s.sendall(('%s %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: python-requests/2.31.0\r\nContent-Type: application/json\r\nContent-Length: %d\r\nConnection: close\r\n\r\n' % (method, path, host, len(b))).encode() + b)
        r = s.recv(1800); s.close()
        h, _, bd = r.partition(b'\r\n\r\n')
        ls = h.decode('latin1').split('\r\n')
        code = ls[0].split(' ')[1] if len(ls[0].split(' ')) > 1 else ls[0]
        srv = ''
        for l in ls[1:]:
            if l.lower().startswith('server:'): srv = l.split(':', 1)[1].strip()
        return '%s %s n=%d %s' % (code, srv, len(bd), bd[:100].decode('utf8', 'replace').replace('\n', ' '))
    except Exception as e:
        return 'EXC ' + repr(e)[:70]

H = 'api.testing.aws.rewardgateway.com'
print('ROOT', probe(H, '/')[:220])
try:
    s = socket.create_connection((H, 443), timeout=8); s = ctx.wrap_socket(s, server_hostname=H)
    c = s.getpeercert(binary_form=True); s.close()
    pem = ssl.DER_cert_to_PEM_cert(c).encode()
    p = subprocess.run(['openssl', 'x509', '-noout', '-subject', '-issuer', '-ext', 'subjectAltName', '-dates'], input=pem, capture_output=True, timeout=10)
    print('CERT', (p.stdout or b'').decode('utf8', 'replace').replace('\n', ' ')[:500])
except Exception as e:
    print('cert err', repr(e)[:80])

for p in ['/health', '/healthz', '/v3', '/v3/retailmeta/suppliers', '/auth/access_token', '/.well-known/openid-configuration',
          '/auth/jwks', '/user/me', '/scheme', '/graphql', '/openapi.json', '/swagger.json', '/swagger/v1/swagger.json',
          '/api', '/v1', '/v2', '/admin', '/docs']:
    print('A', p, probe(H, p)[:150])

H2 = 'identity.testing.aws.rewardgateway.com'
print('ID ROOT', probe(H2, '/')[:220])
for p in ['/.well-known/openid-configuration', '/auth/access_token', '/access_token', '/auth/jwks', '/user/info']:
    print('I', p, probe(H2, p)[:150])

print('WC random', probe('zz9rand.testing.aws.rewardgateway.com', '/')[:120])
print('api.test.rewardgateway.com', probe('api.test.rewardgateway.com', '/')[:150])
