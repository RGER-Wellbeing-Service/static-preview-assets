import socket, ssl, json, sys, time, subprocess
import urllib.request, urllib.error
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

def get(url, ua='python-requests/2.31.0', data=None, hdrs=None, timeout=15):
    h = {'User-Agent': ua}
    if hdrs: h.update(hdrs)
    req = urllib.request.Request(url, data=data, headers=h)
    t0 = time.time()
    try:
        r = urllib.request.urlopen(req, timeout=timeout, context=ctx)
        b = r.read(300)
        return '%s %s ct=%s n=%s %s d=%.1f' % (r.status, r.headers.get('server',''), (r.headers.get('content-type') or '')[:24], len(b), b[:110].decode('utf8','replace').replace('\n',' '), time.time()-t0)
    except urllib.error.HTTPError as e:
        b = e.read(300)
        return '%s %s ct=%s n=%s %s d=%.1f' % (e.code, e.headers.get('server',''), (e.headers.get('content-type') or '')[:24], len(b), b[:110].decode('utf8','replace').replace('\n',' '), time.time()-t0)
    except Exception as e:
        return 'EXC %s d=%.1f' % (repr(e)[:100], time.time()-t0)

print('EGRESS', end=' ')
try:
    print(urllib.request.urlopen('https://checkip.amazonaws.com', timeout=10, context=ctx).read().decode().strip())
except Exception as e:
    print('ERR', repr(e)[:80])

for h in ['api.testing.aws.rewardgateway.net', 'identity.testing.aws.rewardgateway.net']:
    try:
        inf = socket.getaddrinfo(h, 443, proto=socket.IPPROTO_TCP)
        ips = sorted(set(x[4][0] for x in inf))
        print('DNS', h, ips)
    except Exception as e:
        print('DNS_ERR', h, repr(e)[:90])

for h in ['api.testing.aws.rewardgateway.net', 'identity.testing.aws.rewardgateway.net']:
    print('==', h)
    for path in ['/', '/.well-known/openid-configuration', '/auth/jwks', '/helpers/lookup-scopes']:
        print('GET', path, get('https://'+h+path))
