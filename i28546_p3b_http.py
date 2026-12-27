import socket, ssl, time

HOSTS = [
    ('checkout.production.core.rg-cdn.net', '54.230.114.42'),
    ('rg-consent.production.core.rg-cdn.net', '52.19.77.90'),
    ('rg-auth.production.core.rg-cdn.net', '15.197.227.95'),
    ('rg-search.production.core.rg-cdn.net', '54.229.251.53'),
    ('tableau-2024-2-5.production.core.rg-cdn.net', '40.180.139.227'),
    ('rg-metadata.production.core.rg-cdn.net', '34.248.42.166'),
    ('rg-reporting.production.core.rg-cdn.net', '52.208.65.58'),
    ('rgsuperset.production.core.rg-cdn.net', '54.217.76.223'),
    ('rg-emaildigest.production.core.rg-cdn.net', '34.253.217.67'),
    ('rg-pma.production.core.rg-cdn.net', '52.49.32.208'),
]

def probe(ip, port, tlsflag, host, t=3.5, mx=1500, path='/'):
    t0 = time.time()
    try:
        s = socket.create_connection((ip, port), timeout=t)
        s.settimeout(t)
        cn = ''
        if tlsflag:
            cs = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            cs.check_hostname = False
            cs.verify_mode = ssl.CERT_NONE
            s = cs.wrap_socket(s, server_hostname=host)
            try:
                c = s.getpeercert()
                for r in c.get('subject', ()):
                    for k, v in r:
                        if k == 'commonName':
                            cn = v
            except Exception:
                pass
        s.sendall(('GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\nConnection: close\r\n\r\n' % (path, host)).encode())
        d = b''
        while len(d) < mx:
            try:
                x = s.recv(2048)
            except Exception:
                break
            if not x:
                break
            d += x
        s.close()
        head, _, body = d.partition(b'\r\n\r\n')
        hl = head.decode('latin1', 'replace').split('\r\n')
        st = (hl[0] if hl else '')[:50]
        keep = {}
        for h in hl[1:]:
            k = h.split(':', 1)[0].lower()
            if k in ('server', 'location', 'content-type', 'content-length', 'x-powered-by', 'www-authenticate'):
                keep[k] = h.split(':', 1)[1].strip()[:70]
        bt = body[:110].decode('latin1', 'replace').replace('\r', ' ').replace('\n', ' ')
        kk = ' '.join('%s=%s' % (k, v) for k, v in keep.items())
        return '%s %.1fs cn=%s | %s | %s' % (st, time.time() - t0, cn[:40], kk[:130], bt)
    except Exception as e:
        return 'ERR %s %s %.1fs' % (type(e).__name__, str(e)[:45], time.time() - t0)

for host, ip in HOSTS:
    short = host.split('.')[0]
    print('S', short, probe(ip, 443, True, host))
    print('P', short, probe(ip, 80, False, host))

# DNS correlation for public counterparts
import struct, random
from_ = 'checkout.rewardgateway.net search.rewardgateway.net consent.rewardgateway.com consent.rewardgateway.net auth.rewardgateway.net authentication.rewardgateway.net tableau.rewardgateway.net'
for n in from_.split():
    try:
        res = socket.getaddrinfo(n, None, socket.AF_INET)
        ips = sorted(set(x[4][0] for x in res))
        print('D', n, ','.join(ips))
    except Exception as e:
        print('D', n, 'ERR', type(e).__name__)
print('DONE')
