import socket, ssl, time, http.client

UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'
V3 = 'application/vnd.rewardgateway+json; version=3.0'
API = 'api.testing.aws.rewardgateway.net'
MNG = 'manage.testing.aws.rewardgateway.net'
PRD = 'api.rewardgateway.net'

def dns(h):
    try:
        return socket.gethostbyname_ex(h)[2]
    except Exception as e:
        return 'ERR'

def fetch(host, path, hdrs=None, timeout=8):
    t0 = time.time()
    try:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        c = http.client.HTTPSConnection(host, 443, timeout=timeout, context=ctx)
        h = {'User-Agent': UA, 'Accept-Encoding': 'identity'}
        if hdrs:
            h.update(hdrs)
        c.request('GET', path, headers=h)
        r = c.getresponse()
        b = r.read(1500)
        hd = {k.lower(): v for k, v in r.getheaders()}
        return '%s -> %d len=%d srv=%s ct=%s t=%.1f BODY=%r' % (
            path, r.status, len(b), hd.get('server'), hd.get('content-type'),
            time.time() - t0, b[:220])
    except Exception as e:
        return '%s -> ERR %r t=%.1f' % (path, e, time.time() - t0)

def http_plain(host, path='/', timeout=8):
    try:
        c = http.client.HTTPConnection(host, 80, timeout=timeout)
        c.request('GET', path, headers={'User-Agent': UA})
        r = c.getresponse()
        return 'HTTP %d %r' % (r.status, r.read(120)[:120])
    except Exception as e:
        return 'ERR %r' % e

print('HOST', socket.gethostname(), 'EGRESS', http_plain('checkip.amazonaws.com'), flush=True)
print('DNS api.stg', dns(API), 'manage.stg', dns(MNG), 'prod', dns(PRD), flush=True)
print('STG /healthz', fetch(API, '/healthz', {'Accept': V3}), flush=True)
print('STG lookup-client', fetch(API, '/helpers/lookup-client?clientId=identity', {'Accept': V3}), flush=True)
print('STG lookup-scopes', fetch(API, '/helpers/lookup-scopes?clientId=instantsavings&scopes=user.read', {'Accept': V3}), flush=True)
print('STG root', fetch(API, '/', {'Accept': V3}), flush=True)
print('STG sup1cred', fetch(API, '/retailmeta/suppliers/1/credentials', {'Accept': V3}), flush=True)
print('STG integrations', fetch(API, '/schemes/8bc011d2-0a4b-47a9-8c42-e5f7c91c720f/integrations', {'Accept': V3}), flush=True)
print('MNG /', fetch(MNG, '/', {'Accept': 'text/html'}), flush=True)
print('PRD healthz', fetch(PRD, '/healthz', {'Accept': V3}), flush=True)
print('END', flush=True)
