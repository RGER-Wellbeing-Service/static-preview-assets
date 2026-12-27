import socket, time, requests, urllib3
urllib3.disable_warnings()
HOSTS = [
  'rgsuperset.production.core.rg-cdn.net',
  'analytics.rewardgateway.net',
  'rg-reporting.production.core.rg-cdn.net',
  'reporting.rewardgateway.net',
]
out=[]
for host in HOSTS:
    try:
        ips = socket.gethostbyname_ex(host)
    except Exception as e:
        ips = repr(e)
    out.append('DNS %s -> %s' % (host, ips))
    for scheme in ('https','http'):
        url = '%s://%s/' % (scheme, host)
        try:
            t0=time.time()
            r = requests.get(url, timeout=12, verify=False, allow_redirects=False,
                             headers={'User-Agent':'Mozilla/5.0'})
            dt=time.time()-t0
            hd = {k:v for k,v in r.headers.items() if k.lower() in ('server','content-type','location','content-length','set-cookie','x-powered-by','x-superset-version','date','via')}
            out.append('%s => %s len=%d %.1fs %s' % (url, r.status_code, len(r.content), dt, str(hd)[:300]))
            out.append('  body: ' + repr(r.content[:200]))
        except Exception as e:
            out.append('%s => ERR %s' % (url, repr(e)[:160]))
print('\n'.join(out)[:11500])
