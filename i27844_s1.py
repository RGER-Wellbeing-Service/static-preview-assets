import socket, os, json, http.client, time, ssl

UA = 'curl/7.88.1'
def ip(h):
    try: return socket.gethostbyname(h)
    except Exception: return 'ERR'

def p80(host, path='/', timeout=6):
    try:
        c = http.client.HTTPConnection(host, 80, timeout=timeout)
        c.request('GET', path, headers={'User-Agent': UA, 'Host': host, 'Accept': '*/*'})
        r = c.getresponse(); b = r.read(400)
        sq = b'rg.aws.production.wellbeing.squid' in b
        return '%s[%s] %d srv=%s sq=%s via=%s B=%r' % (host, ip(host), r.status, (r.getheader('server') or '')[:16], sq, r.getheader('via'), b[:60])
    except Exception as e:
        return '%s[%s] ERR %r' % (host, ip(host), repr(e)[:80])

# sq5 leftovers
try:
    d = json.load(open('/tmp/i26167_sq5.json'))
    print('SQ5 keys', list(d.keys())[:20], flush=True)
    for k in list(d.keys())[:6]:
        v = d[k]
        print(' SQ5', k, str(v)[:260].replace('\n', ' '), flush=True)
except Exception as e:
    print('sq5 err', repr(e)[:100], flush=True)

HOSTS = ['api.testing.aws.rewardgateway.net', 'api.rewardgateway.net', 'manage.testing.aws.rewardgateway.net',
         'webservices.storedvalue.com', 'svc.storedvalue.com', 'wbiprod.storedvalue.com', 'sftp.storedvalue.com',
         'portal.storedvalue.com', 'wbicert.storedvalue.com', 'svc-cert.storedvalue.com',
         'example.com', 'www.google.com', 'api.xoxoday.com', 'api.tangocard.com', 'beta-api.thereward.store',
         'api-dark.youronlinevouchers.com', 'checkip.amazonaws.com']
for h in HOSTS:
    print('P80', p80(h), flush=True)
print('END', flush=True)
