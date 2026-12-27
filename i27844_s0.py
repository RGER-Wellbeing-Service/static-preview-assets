import socket, os, glob, time, http.client

UA = 'curl/7.88.1'
def hdrs80(host, path='/', timeout=8):
    try:
        c = http.client.HTTPConnection(host, 80, timeout=timeout)
        c.request('GET', path, headers={'User-Agent': UA, 'Host': host, 'Accept': '*/*'})
        r = c.getresponse(); b = r.read(200)
        h = {k.lower(): v for k, v in r.getheaders()}
        return '%s %d hdr=%s BODY=%r' % (host, r.status, {k: h.get(k) for k in ('server','via','x-cache','x-squid-error','content-type','location')}, b[:120])
    except Exception as e:
        return '%s ERR %r' % (host, e)

print('HOST', socket.gethostname(), 'uid', os.getuid(), flush=True)
try:
    print('RESOLV', open('/etc/resolv.conf').read().replace('\n', ' | ')[:200], flush=True)
except Exception as e:
    print('resolv err', e)
print('ENVPROXY', {k: v for k, v in os.environ.items() if 'proxy' in k.lower() or 'squid' in k.lower()}, flush=True)
print('TMP', [os.path.basename(x) + ':' + str(os.path.getsize(x)) for x in sorted(glob.glob('/tmp/i26*') + glob.glob('/tmp/i27*') + glob.glob('/tmp/i278*'))][:40], flush=True)

for h in ['checkip.amazonaws.com', 'api.ipify.org', 'icanhazip.com']:
    print('P80', hdrs80(h), flush=True)

for n in ['squid', 'squid.production.wellbeing.priv', 'rg.aws.production.wellbeing.squid', 'wellbeing.squid',
          'squid.wellbeing.priv', 'proxy', 'http-proxy', 'egress-squid', 'squid.aws.production.wellbeing']:
    try:
        print('DNS', n, socket.gethostbyname_ex(n)[2], flush=True)
    except Exception as e:
        print('DNS', n, 'ERR', repr(e)[:60], flush=True)
print('END', flush=True)
