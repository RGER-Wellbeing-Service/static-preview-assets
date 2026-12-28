import socket, re
from concurrent.futures import ThreadPoolExecutor

IPS = ['10.32.193.117', '10.32.169.36', '10.32.245.7']
DEFAULT_HINT = b'thirdparty internal service'

hosts = [
    'wellbeing.priv', 'production.wellbeing.priv', 'staging.wellbeing.priv', 'testing.wellbeing.priv',
    'wellbeing.production.wellbeing.priv', 'wellbeing.wellbeing.priv', 'wb.production.wellbeing.priv',
    'production.production.wellbeing.priv', 'prod.production.wellbeing.priv', 'default.production.wellbeing.priv',
    'movespring.production.wellbeing.priv', 'rewardgateway.production.wellbeing.priv',
    'rgcore.production.wellbeing.priv', 'core.production.wellbeing.priv', 'svc.production.wellbeing.priv',
    'service.production.wellbeing.priv', 'services.production.wellbeing.priv', 'apps.production.wellbeing.priv',
    'backend.production.wellbeing.priv', 'internal-api.production.wellbeing.priv', 'api-v1.production.wellbeing.priv',
    'v1.production.wellbeing.priv', 'v2.production.wellbeing.priv', 'v3.production.wellbeing.priv',
    'thirdparty.production.aws.rewardgateway.net', 'thirdparty-internal.production.aws.rewardgateway.net',
    'thirdparty.production.core.rg-cdn.net', 'thirdparty.core.rg-cdn.net',
    'thirdparty.aws.rewardgateway.net', 'thirdparty.rewardgateway.net', 'thirdparty.rewardgateway.co.uk',
    'thirdparty.rg-cdn.net', 'thirdparty.production.rg-cdn.net',
    'wellbeing.aws.rewardgateway.net', 'wellbeing.rewardgateway.net',
    'wb.rewardgateway.com', 'wb.rewardgateway.net', 'wb.rewardgateway.co.uk',
    'puppeteer.wb.rewardgateway.com', 'puppeteer.wb.rewardgateway.net',
    'thirdparty-internal.wellbeing.priv', 'thirdparty-internal.prod.wellbeing.priv',
    'internal.thirdparty.production.wellbeing.priv', 'api.thirdparty.production.wellbeing.priv',
    'svc.thirdparty.production.wellbeing.priv', 'thirdparty.svc.production.wellbeing.priv',
    'puppeteer.thirdparty.production.wellbeing.priv', 'puppeteer.thirdparty.wellbeing.priv',
    'temporal.production.aws.rewardgateway.net', 'pgadmin.production.aws.rewardgateway.net',
    'pgread.production.aws.rewardgateway.net', 'pgwrite.production.aws.rewardgateway.net',
    'temporal-ui.production.aws.rewardgateway.net', 'temporal-admin-tools.production.aws.rewardgateway.net',
    'otelcollector.production.wellbeing.priv', 'otel-collector.production.wellbeing.priv',
    'nats-service.production.wellbeing.priv', 'temporal-admin-tools-service.production.wellbeing.priv',
]
hosts = list(dict.fromkeys(hosts))

def http_get(ip, host, timeout=3.0, maxb=2000):
    try:
        s = socket.create_connection((ip, 80), timeout)
        s.settimeout(timeout)
        s.sendall(('GET / HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nConnection: close\r\n\r\n' % host).encode())
        d = b''
        while len(d) < maxb:
            try:
                c = s.recv(8192)
            except socket.timeout:
                break
            if not c:
                break
            d += c
        s.close()
        hdr, _, body = d.partition(b'\r\n\r\n')
        m = re.search(rb'HTTP/\S+\s+(\d+)', hdr.split(b'\r\n', 1)[0])
        return (int(m.group(1)) if m else 0), body
    except Exception as e:
        return -1, repr(e)[:80].encode()

def probe(h):
    return h, http_get(IPS[0], h)

hits = []
with ThreadPoolExecutor(max_workers=48) as ex:
    for h, (c, b) in ex.map(probe, hosts):
        if DEFAULT_HINT in b:
            continue
        if c == 404 and len(b) < 120 and b'not found' in b.lower():
            continue
        hits.append((h, c, b[:160]))
print('N', len(hosts), 'HITS', len(hits))
for h, c, b in hits[:40]:
    print('HIT', repr(h), c, repr(b)[:180])
print('DONE')
