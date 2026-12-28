import socket, re
from concurrent.futures import ThreadPoolExecutor

IPS = ['10.32.193.117', '10.32.169.36', '10.32.245.7']
OTHER = ['10.32.176.127', '10.32.193.142', '10.32.233.126']  # nats/otel ALB (comparison only)
DEFAULT_HINT = b'thirdparty internal service'

BASES = [
    'puppeteer', 'nats', 'otel', 'otelcollector', 'otel-collector', 'temporal', 'temporal-ui',
    'temporal-admin-tools', 'pgread', 'pgwrite', 'pgadmin',
    'thirdparty', 'thirdparty-internal', 'thirdparty-internal-service', 'thirdparty-service', 'thirdparty-api',
    'thirdparty-internal-api', 'thirdparty-integration', 'thirdparty-integrations', 'thirdparty-vouchers',
    'thirdparty-rewards', 'thirdparty-fulfilment', 'thirdparty-fulfillment', 'thirdparty-cluster',
    'integration', 'integrations', 'reward-integration', 'reward-integrations',
    'voucher', 'vouchers', 'voucher-api', 'voucher-service', 'voucher-order', 'ecode', 'ecodes', 'ecode-api',
    'ecode-order', 'ecodeorder', 'code-order', 'codeorder', 'order', 'orders', 'order-api', 'order-service',
    'giftcard', 'giftcards', 'gift-card', 'giftcard-service', 'egift', 'egiftcard', 'reward', 'rewards',
    'reward-api', 'reward-order', 'rewardorder', 'reward-service', 'reward-vendor', 'rewardvendor',
    'catalog', 'catalogs', 'catalogue', 'catalogue-service', 'catalog-service', 'product', 'products',
    'provider', 'providers', 'vendor', 'vendors', 'vendor-api', 'vendor-integration', 'supplier', 'suppliers',
    'supplier-api', 'merchant', 'merchants', 'credit', 'credits', 'redemption', 'redemptions',
    'fulfilment', 'fulfillment', 'fulfilment-service', 'retailmeta', 'retail-meta', 'retailmeta-api',
    'retailmeta-service', 'storedvalue', 'svs', 'tango', 'xoxoday', 'runa', 'wegift', 'trs', 'yov',
    'snapshot', 'snapshot-api', 'snapshot-web', 'sync', 'partner', 'admin', 'app', 'console', 'live',
    'manage', 'wim', 'whoami', 'health', 'thumbor', 'thumbor-proxy', 'traefik', 'rg-internal', 'rg',
    'api', 'gateway', 'proxy',
]

SUFFIXES = ['.wb.rewardgateway.com', '.wb.rewardgateway.net', '.rewardgateway.com', '.rewardgateway.co.uk',
            '.rg-cdn.net', '.production.rg-cdn.net', '.core.rg-cdn.net', '.aws.rewardgateway.net',
            '.production.aws.rewardgateway.net', '.internal.wellbeing.priv', '.production.internal.wellbeing.priv']

hosts = []
for b in BASES:
    for s in SUFFIXES:
        hosts.append(b + s)
hosts += ['thirdparty.production.wellbeing.priv', 'thirdparty-internal-service.production.wellbeing.priv',
          'puppeteer.wb.rewardgateway.com', 'thumbor.wb.rewardgateway.com']
hosts = list(dict.fromkeys(hosts))

def http_get(ip, host, path='/', timeout=3.0, maxb=2500):
    try:
        s = socket.create_connection((ip, 80), timeout)
        s.settimeout(timeout)
        s.sendall(('GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\nConnection: close\r\n\r\n' % (path, host)).encode())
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
with ThreadPoolExecutor(max_workers=64) as ex:
    for h, (c, b) in ex.map(probe, hosts):
        if DEFAULT_HINT in b:
            continue
        if c == 404 and len(b) < 120 and b'not found' in b.lower():
            continue
        hits.append((h, c, b[:200]))
print('TOTAL', len(hosts), 'HITS', len(hits))
for h, c, b in hits[:60]:
    print('HIT', repr(h), c, repr(b)[:200])

# Host = the VIP IPs themselves
for ip in IPS:
    c, b = http_get(IPS[0], ip)
    print('HOSTIP', ip, c, 'DEFAULT404' if DEFAULT_HINT in b else repr(b[:120]))

# comparison: what does the nats/otel ALB default respond with?
for h in ['x', 'nats.production.wellbeing.priv', 'otel.production.wellbeing.priv', 'puppeteer.production.wellbeing.priv']:
    c, b = http_get(OTHER[0], h)
    print('OTHER', h, c, repr(b[:160]))
# a few candidate hosts against OTHER for info
for h in ['temporal.production.wellbeing.priv', 'pgread.production.wellbeing.priv',
          'pgwrite.production.wellbeing.priv', 'temporal-ui.production.wellbeing.priv',
          'temporal-admin-tools.production.wellbeing.priv', 'thirdparty.production.wellbeing.priv',
          'thirdparty-internal-service.production.wellbeing.priv']:
    c, b = http_get(OTHER[0], h)
    print('OTHER2', h, c, repr(b[:160]))
print('DONE')
