import socket, re, json
from concurrent.futures import ThreadPoolExecutor

IPS = ['10.32.193.117', '10.32.169.36', '10.32.245.7']
DEFAULT_HINT = b'thirdparty internal service'

BASES = [
    # thirdparty stack ECS services / task families / containers
    'nats-service', 'otelcollector-service', 'pgread-service', 'pgwrite-service', 'puppeteer-service',
    'temporal-service', 'temporal-admin-tools-service', 'temporal-ui-service',
    'thirdparty-nats', 'thirdparty-otelcollector', 'thirdparty-pgread', 'thirdparty-pgwrite',
    'thirdparty-puppeteer', 'thirdparty-temporal', 'thirdparty-temporal-admin-tools', 'thirdparty-temporal-ui',
    'nats', 'otelcollector', 'otel-collector', 'pgadmin', 'pgread', 'pgwrite', 'pgadmin4', 'puppeteer',
    'temporal', 'temporal-admin-tools', 'temporal-ui', 'thumbor', 'thumbor-proxy',
    # wellbeing stack services
    'admin', 'analyzer', 'app', 'auditor', 'badger', 'console', 'destroyer', 'indexer', 'live', 'localizer',
    'maintainer', 'maker', 'nfsyncer', 'notifier', 'orchestrator', 'partner', 'piper', 'programmer',
    'reporter', 'rg-communicator', 'rg-internal', 'scheduler', 'scorer', 'sender', 'slacker', 'snapshot-api',
    'snapshot-web', 'sync', 'syncer', 'traefik', 'wim', 'whoami', 'health', 'manage',
    # thirdparty integration words
    'thirdparty', 'thirdparty-internal', 'thirdparty-internal-service', 'thirdparty-service', 'thirdparty-api',
    'thirdparty-internal-api', 'thirdparty-integration', 'thirdparty-integrations', 'thirdparty-vouchers',
    'thirdparty-rewards', 'thirdparty-fulfilment', 'thirdparty-fulfillment',
    'integration', 'integrations', 'reward-integration', 'reward-integrations',
    'voucher', 'vouchers', 'voucher-api', 'ecode', 'ecodes', 'ecode-api', 'order', 'orders', 'order-api',
    'giftcard', 'giftcards', 'gift-card', 'egift', 'egiftcard', 'reward', 'rewards', 'reward-api',
    'catalog', 'catalogs', 'product', 'products', 'catalogue',
    'provider', 'providers', 'vendor', 'vendors', 'supplier', 'suppliers', 'merchant', 'merchants',
    'credit', 'credits', 'storedvalue', 'svs', 'tango', 'xoxoday', 'runa', 'yov', 'youronlinevouchers',
    'wegift', 'trs', 'blackhawk', 'cashstar', 'tangocard', 'plum', 'retailmeta', 'retail-meta',
    'snapshot', 'rewards', 'voucher-service', 'reward-service',
]

SUFFIXES = ['', '.production.wellbeing.priv', '.wellbeing.priv', '.prod.wellbeing.priv',
            '.production.aws.rewardgateway.net', '.production.core.rg-cdn.net', '.rewardgateway.net',
            '.internal', '.internal.rewardgateway.net', '.wellbeing.internal', '.production.internal',
            '.svc.cluster.local', '.default.svc.cluster.local', '.thirdparty.production.wellbeing.priv']

hosts = []
for b in BASES:
    for s in SUFFIXES:
        hosts.append(b + s)
hosts += [
    'puppeteer.production.wellbeing.priv',
    'nats.production.wellbeing.priv', 'otel.production.wellbeing.priv',
    'thirdparty.production.wellbeing.priv',
    'thirdparty-internal-nlb-aa88974c7f98e2cf.elb.eu-west-1.amazonaws.com',
    'rg-internal-nlb-3239e1b935eefc45.elb.eu-west-1.amazonaws.com',
    'rg-internal-nlb-aa7b3431a4904078.elb.eu-west-1.amazonaws.com',
    'api.rewardgateway.net', 'api.testing.aws.rewardgateway.net',
    'manage-ecs.au-1.bminus.rewardgateway.net', 'app-ecs.au-1.bminus.rewardgateway.net',
    'admin-ecs.au-1.bminus.rewardgateway.net', 'assets.wb.rewardgateway.com',
    'thirdparty.production.wellbeing.priv:80', 'thirdparty:80',
]
hosts = list(dict.fromkeys(hosts))

def http_get(ip, host, path='/', timeout=3.0, maxb=3000):
    try:
        s = socket.create_connection((ip, 80), timeout)
        s.settimeout(timeout)
        req = ('GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\nConnection: close\r\n\r\n'
               % (path, host)).encode()
        s.sendall(req)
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
        first = hdr.split(b'\r\n', 1)[0] if hdr else b''
        m = re.search(rb'HTTP/\S+\s+(\d+)', first)
        code = int(m.group(1)) if m else 0
        return code, body
    except Exception as e:
        return -1, repr(e)[:80].encode()

# Phase 1: sweep on .117 only
def probe(h):
    c, b = http_get(IPS[0], h)
    return h, c, b

hits = []
with ThreadPoolExecutor(max_workers=64) as ex:
    for h, c, b in ex.map(probe, hosts):
        if DEFAULT_HINT in b:
            continue
        if c == 404 and len(b) < 120 and b'not found' in b.lower():
            continue
        hits.append((h, c, b[:200]))

print('TOTAL_HOSTS', len(hosts), 'HITS', len(hits))
for h, c, b in hits[:80]:
    print('HIT', repr(h), c, repr(b)[:260])

# Phase 2: confirm hits across all 3 IPs
for h, c, b in hits[:40]:
    row = []
    for ip in IPS:
        cc, bb = http_get(ip, h)
        row.append('%s:%d/%d' % (ip.split('.')[-1], cc, len(bb)))
    print('CONFIRM', repr(h), ' '.join(row))
print('DONE')
