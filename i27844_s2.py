import socket, http.client

UA = 'curl/7.88.1'
def ip(h):
    try: return socket.gethostbyname(h)
    except Exception: return 'ERR'

def p80(host, timeout=5, path='/'):
    try:
        c = http.client.HTTPConnection(host, 80, timeout=timeout)
        c.request('GET', path, headers={'User-Agent': UA, 'Host': host, 'Accept': '*/*'})
        r = c.getresponse(); b = r.read(400)
        sq = 'rg.aws.production.wellbeing.squid' in b.decode('latin1')
        return '%s[%s] %d srv=%s sq=%s via=%s err=%s B=%r' % (host[:34], ip(host), r.status, (r.getheader('server') or '')[:14], sq, r.getheader('via'), (r.getheader('x-squid-error') or '')[:18], b[:50])
    except Exception as e:
        return '%s[%s] ERR %r' % (host[:34], ip(host), repr(e)[:60])

HOSTS = ['api.testing.aws.rewardgateway.net', 'api.rewardgateway.net',
         'webservices.storedvalue.com', 'svc.storedvalue.com', 'wbiprod.storedvalue.com',
         'sftp.storedvalue.com', 'portal.storedvalue.com', 'wbicert.storedvalue.com',
         'webservices-cert.storedvalue.com', 'svc-cert.storedvalue.com',
         'example.com', 'api.tangocard.com', 'api.xoxoday.com', 'beta-api.thereward.store',
         'api-dark.youronlinevouchers.com', 'checkip.amazonaws.com']
for h in HOSTS:
    print('P80', p80(h), flush=True)
print('END', flush=True)
