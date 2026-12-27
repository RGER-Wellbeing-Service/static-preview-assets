import socket, time, ssl, urllib.request, urllib.error
ctx = ssl._create_unverified_context()
HOSTS = [
  'rgsuperset.production.core.rg-cdn.net',
  'analytics.rewardgateway.net',
  'rg-reporting.production.core.rg-cdn.net',
  'reporting.rewardgateway.net',
]
out=[]
def go(url):
    req = urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
    t0=time.time()
    try:
        r = urllib.request.urlopen(req, timeout=12, context=ctx)
        body = r.read(400)
        return '%s => %s len=%s %.1fs hdr=%s body=%r' % (url, r.status, r.headers.get('content-length'), time.time()-t0, str(dict(r.headers))[:300], body[:200])
    except urllib.error.HTTPError as e:
        body = e.read(400)
        return '%s => HTTP %s %.1fs hdr=%s body=%r' % (url, e.code, time.time()-t0, str(dict(e.headers))[:300], body[:200])
    except Exception as e:
        return '%s => ERR %s' % (url, repr(e)[:160])
for host in HOSTS:
    try: ips = socket.gethostbyname_ex(host)
    except Exception as e: ips = repr(e)
    out.append('DNS %s -> %s' % (host, ips))
    out.append(go('https://%s/' % host))
    out.append(go('http://%s/' % host))
print('\n'.join(out)[:11500])
