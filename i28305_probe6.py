import socket, ssl, json, subprocess, urllib.request
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

def doh(name, typ):
    try:
        u = 'https://cloudflare-dns.com/dns-query?name=%s&type=%s' % (name, typ)
        r = urllib.request.Request(u, headers={'Accept': 'application/dns-json', 'User-Agent': 'python-requests/2.31.0'})
        j = json.loads(urllib.request.urlopen(r, timeout=10, context=ctx).read())
        return [(x.get('type'), x.get('data')) for x in j.get('Answer', [])]
    except Exception as e:
        return 'ERR'

print('AAAA api', doh('api.testing.aws.rewardgateway.net', 'AAAA'))
print('AAAA identity', doh('identity.testing.aws.rewardgateway.net', 'AAAA'))

try:
    p = subprocess.run(['openssl', 's_client', '-connect', 'identity.testing.aws.rewardgateway.net:443', '-servername', 'identity.testing.aws.rewardgateway.net'], input=b'', capture_output=True, timeout=12)
    pem = subprocess.run(['openssl', 'x509', '-noout', '-ext', 'subjectAltName'], input=p.stdout, capture_output=True, timeout=10)
    print('SAN-IDENTITY', (pem.stdout or b'').decode('utf8', 'replace').replace('\n', ' ')[:900])
except Exception as e:
    print('openssl err', repr(e)[:100])

def probe(host, port=443):
    try:
        s = socket.create_connection((host, port), timeout=8)
        if port == 443:
            s = ctx.wrap_socket(s, server_hostname=host)
        s.sendall(('GET / HTTP/1.1\r\nHost: %s\r\nUser-Agent: python-requests/2.31.0\r\nConnection: close\r\n\r\n' % host).encode())
        b = s.recv(1500); s.close()
        h, _, body = b.partition(b'\r\n\r\n')
        ls = h.decode('latin1').split('\r\n')
        code = ls[0].split(' ')[1] if len(ls[0].split(' ')) > 1 else ls[0]
        srv = ''
        for l in ls[1:]:
            if l.lower().startswith('server:'): srv = l.split(':', 1)[1].strip()
        return '%s %s n=%s %s' % (code, srv, len(body), body[:70].decode('utf8', 'replace').replace('\n', ' '))
    except Exception as e:
        return 'EXC ' + repr(e)[:60]

names = ['testing.core.rg-cdn.net', 'rg-core.testing.core.rg-cdn.net', 'api.rg-core.testing.core.rg-cdn.net',
         'api.testing.core.rg-cdn.net', 'perkz.testing.aws.rewardgateway.net', 'trunk.testing.aws.rewardgateway.net',
         'api.trunk.testing.aws.rewardgateway.net']
for n in names:
    try:
        ips = sorted(set(x[4][0] for x in socket.getaddrinfo(n, 443, proto=socket.IPPROTO_TCP)))[:4]
    except Exception as e:
        ips = 'ERR ' + repr(e)[:40]
    print('DNS', n, ips)
    print('GET', probe(n)[:150])

print('### alt ports on api.testing GA')
for pt in [8080, 8443]:
    print('port', pt, probe('api.testing.aws.rewardgateway.net', pt)[:120])
