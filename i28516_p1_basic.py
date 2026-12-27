import socket, ssl, subprocess, time, json

def sh(c, t=20):
    try:
        return subprocess.run(c, shell=True, capture_output=True, text=True, timeout=t).stdout.strip()
    except Exception as e:
        return 'ERR ' + repr(e)[:60]

print('HOST', socket.gethostname())
print('EGRESS', sh('curl -sS -m 8 https://checkip.amazonaws.com'))
hosts = ['emaildigest.production.aws.rewardgateway.net',
         'rg-emaildigest.production.core.rg-cdn.net',
         'emaildigest.rewardgateway.net',
         'emaildigest.testing.aws.rewardgateway.net',
         'emaildigest.testing-uat.aws.rewardgateway.net']
for h in hosts:
    try:
        ips = sorted(set(x[4][0] for x in socket.getaddrinfo(h, None)))
        print('DNS', h, ips)
    except Exception as e:
        print('DNSERR', h, type(e).__name__, str(e)[:40])

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

def probe(host, port, path='/', sni=None, timeout=10, show=500):
    t0 = time.time()
    try:
        s = socket.create_connection((host, port), timeout=timeout)
        if port in (443, 8443):
            s = ctx.wrap_socket(s, server_hostname=sni or host)
        s.settimeout(timeout)
        req = 'GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\nConnection: close\r\n\r\n' % (path, sni or host)
        s.sendall(req.encode())
        data = b''
        while len(data) < 20000:
            try:
                d = s.recv(4096)
            except Exception:
                break
            if not d:
                break
            data += d
        certinfo = ''
        try:
            c = s.getpeercert()
            certinfo = ' cert_subj=%s san=%s' % (c.get('subject'), c.get('subjectAltName'))
        except Exception:
            pass
        print('PROBE', host, port, path, '%d B %.1fs' % (len(data), time.time() - t0) + certinfo)
        print(repr(data[:show]))
        return data
    except Exception as e:
        print('PROBEERR', host, port, path, type(e).__name__, str(e)[:80], '%.1fs' % (time.time() - t0))
        return b''

d = probe('emaildigest.production.aws.rewardgateway.net', 443, '/', timeout=8, show=600)
probe('emaildigest.production.aws.rewardgateway.net', 80, '/', timeout=8, show=300)
print('--- hdr only ---')
if d:
    print(repr(d.split(b'\r\n\r\n')[0][:800]))
