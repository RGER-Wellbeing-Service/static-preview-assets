import socket, ssl, time, http.client

UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'
V3 = 'application/vnd.rewardgateway+json; version=3.0'

def dns(h):
    try:
        return socket.gethostbyname_ex(h)[2]
    except Exception:
        return 'ERR'

def fetch(host, path='/', hdrs=None, timeout=8):
    try:
        ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
        c = http.client.HTTPSConnection(host, 443, timeout=timeout, context=ctx)
        h = {'User-Agent': UA, 'Accept-Encoding': 'identity'}
        if hdrs: h.update(hdrs)
        c.request('GET', path, headers=h)
        r = c.getresponse(); b = r.read(1200)
        hd = {k.lower(): v for k, v in r.getheaders()}
        return '%s -> %d len=%d srv=%s ct=%s BODY=%r' % (host + path, r.status, len(b), hd.get('server'), hd.get('content-type'), b[:150])
    except Exception as e:
        return '%s -> ERR %r' % (host, e)

def plain80(host, path='/', timeout=6):
    try:
        c = http.client.HTTPConnection(host, 80, timeout=timeout)
        c.request('GET', path, headers={'User-Agent': UA, 'Host': host})
        r = c.getresponse(); b = r.read(300)
        return '%s:80 -> %d len=%d srv=%s LOC=%s BODY=%r' % (host, r.status, len(b), r.getheader('server'), r.getheader('location'), b[:120])
    except Exception as e:
        return '%s:80 -> ERR %r' % (host, e)

print('ipify', fetch('api.ipify.org', '/', {'Accept': '*/*'}), flush=True)
for h in ['apidocs.testing.aws.rewardgateway.net', 'checkout-spa.testing.aws.rewardgateway.net', 'api.testing-uat.aws.rewardgateway.net']:
    print('DNS', h, dns(h), flush=True)
for h in ['apidocs.testing.aws.rewardgateway.net', 'checkout-spa.testing.aws.rewardgateway.net', 'api.testing-uat.aws.rewardgateway.net']:
    print('TLS', fetch(h, '/'), flush=True)
print('P80 api.testing', plain80('api.testing.aws.rewardgateway.net', '/healthz'), flush=True)
print('P80 prod', plain80('api.rewardgateway.net', '/healthz'), flush=True)
print('END', flush=True)
