import socket, ssl, time

HOST = 'rg-consent.production.core.rg-cdn.net'
IP = '52.19.77.90'

PATHS = ['/', '/healthz', '/health', '/readyz', '/diagz', '/livez', '/liveness', '/readiness',
         '/metrics', '/status', '/version', '/info', '/openapi.json', '/docs', '/swagger',
         '/swagger.json', '/api', '/api/healthz', '/v1', '/v1/healthz', '/v1/consents', '/v1/members',
         '/consent', '/consent/healthz', '/consent/v1', '/consent/v1/healthz', '/consent/v1/readyz',
         '/consent/v1/diagz', '/consent/v1/members', '/consent/v1/consents', '/consent/v1/openapi.json',
         '/robots.txt', '/.git/HEAD', '/.env', '/debug', '/actuator/health', '/server-status',
         '/nginx_status', '/sitemap.xml', '/favicon.ico', '/api/v1/healthz', '/api/consent/v1/healthz',
         '/_health', '/healthcheck', '/ping', '/soa', '/soa/healthz']

def req(path, host=HOST, t=3.0, mx=800):
    try:
        s = socket.create_connection((IP, 443), timeout=t)
        s.settimeout(t)
        cs = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        cs.check_hostname = False
        cs.verify_mode = ssl.CERT_NONE
        s = cs.wrap_socket(s, server_hostname=host)
        s.sendall(('GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\nConnection: close\r\n\r\n' % (path, host)).encode())
        d = b''
        while len(d) < mx:
            try:
                x = s.recv(1024)
            except Exception:
                break
            if not x:
                break
            d += x
        s.close()
        head, _, body = d.partition(b'\r\n\r\n')
        hl = head.decode('latin1', 'replace').split('\r\n')
        st = (hl[0] if hl else '')[:40]
        return '%s len=%d %s' % (st, len(body), body[:120].decode('latin1', 'replace').replace('\r', ' ').replace('\n', ' '))
    except Exception as e:
        return 'ERR %s %s' % (type(e).__name__, str(e)[:45])

print('== rg-consent paths')
for p in PATHS:
    r = req(p)
    if '404' in r and 'len=146' in r:
        continue
    print('C', p, r)

print('== other hosts')
for host, ip in [('rg-auth.production.core.rg-cdn.net', '15.197.227.95'),
                 ('rg-emaildigest.production.core.rg-cdn.net', '34.253.217.67')]:
    IP = ip
    for p in ['/healthz', '/readyz']:
        print('X', host.split('.')[0], p, req(p, host=host)[:200])
IP = '54.230.114.42'
for p in ['/', '/healthz']:
    print('X checkout', p, req(p, host='checkout.production.core.rg-cdn.net')[:200])
print('DONE')
