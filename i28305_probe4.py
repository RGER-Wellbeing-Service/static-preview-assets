import socket, ssl, json, subprocess, urllib.request
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

def doh(name, typ='A'):
    try:
        u = 'https://cloudflare-dns.com/dns-query?name=%s&type=%s' % (name, typ)
        r = urllib.request.Request(u, headers={'Accept': 'application/dns-json', 'User-Agent': 'python-requests/2.31.0'})
        j = json.loads(urllib.request.urlopen(r, timeout=10, context=ctx).read())
        ans = [(x.get('type'), x.get('data')) for x in j.get('Answer', [])]
        return ans
    except Exception as e:
        return 'ERR ' + repr(e)[:100]

print('### DoH CNAME chains')
for n in ['api.testing.aws.rewardgateway.net', 'identity.testing.aws.rewardgateway.net', 'static.testing.aws.rewardgateway.net', 'zz9rand.testing.aws.rewardgateway.net']:
    print(n, 'CNAME', doh(n, 'CNAME'))
    print(n, 'A', doh(n, 'A'))

print('### openssl cert')
try:
    for n in ['api.testing.aws.rewardgateway.net', 'identity.testing.aws.rewardgateway.net']:
        p = subprocess.run(['openssl', 's_client', '-connect', n + ':443', '-servername', n], input=b'', capture_output=True, timeout=12)
        pem = subprocess.run(['openssl', 'x509', '-noout', '-subject', '-issuer', '-ext', 'subjectAltName', '-dates'], input=p.stdout, capture_output=True, timeout=10)
        print(n, (pem.stdout or b'').decode('utf8', 'replace').replace('\n', ' | ')[:400], (pem.stderr or b'').decode()[:100])
except Exception as e:
    print('openssl err', repr(e)[:120])

print('### port80 full body (api.testing)')
try:
    s = socket.create_connection(('api.testing.aws.rewardgateway.net', 80), timeout=10)
    s.sendall(b'GET / HTTP/1.1\r\nHost: api.testing.aws.rewardgateway.net\r\nUser-Agent: python-requests/2.31.0\r\nConnection: close\r\n\r\n')
    b = s.recv(4096); s.close()
    print(b.decode('utf8', 'replace')[:600].replace('\n', ' '))
except Exception as e:
    print('p80 exc', repr(e)[:120])
