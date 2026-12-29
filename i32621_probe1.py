import socket, struct, ssl, re, hashlib, time, random, os
from concurrent.futures import ThreadPoolExecutor

RESOLVERS = ['10.32.0.2', '127.0.0.11']
HITS = []

def build_q(name):
    tid = random.randint(0, 65535)
    q = b''.join(bytes([len(x)]) + x.encode() for x in name.split('.')) + b'\x00'
    return struct.pack('!HHHHHH', tid, 0x0100, 1, 0, 0, 0) + q + struct.pack('!HH', 1, 1), tid

def skipname(d, off):
    while off < len(d):
        l = d[off]
        if l == 0: return off + 1
        if l & 0xC0 == 0xC0: return off + 2
        off += 1 + l
    return len(d)

def dns_q(name, res, timeout=2.0):
    """return (rcode, [A ips], [CNAME targets])"""
    try:
        pkt, tid = build_q(name)
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(timeout)
        s.sendto(pkt, (res, 53))
        d, _ = s.recvfrom(2048)
        s.close()
        if len(d) < 12: return (-1, [], [])
        rcode = d[3] & 0x0f
        an = struct.unpack('!H', d[6:8])[0]
        off = 12
        for _ in range(struct.unpack('!H', d[4:6])[0]):
            off = skipname(d, off) + 4
        ips, cn = [], []
        for _ in range(an):
            off = skipname(d, off)
            if off + 10 > len(d): break
            typ, cls, ttl, rdlen = struct.unpack('!HHIH', d[off:off+10])
            off += 10
            if typ == 1 and rdlen == 4:
                ips.append(socket.inet_ntoa(d[off:off+4]))
            elif typ == 5:
                p = off
                parts = []
                while p < len(d):
                    l = d[p]
                    if l == 0: break
                    if l & 0xC0 == 0xC0:
                        # pointer
                        pp = ((l & 0x3f) << 8) | d[p+1]
                        sub = []
                        while pp < len(d):
                            ll = d[pp]
                            if ll == 0: break
                            sub.append(d[pp+1:pp+1+ll].decode('latin1'))
                            pp += 1 + ll
                        parts += sub; break
                    parts.append(d[p+1:p+1+l].decode('latin1')); p += 1 + l
                cn.append('.'.join(parts))
            off += rdlen
        return (rcode, ips, cn)
    except Exception as e:
        return (-2, [], [repr(e)[:40]])

def resolve(name, res=None):
    res = res or RESOLVERS[0]
    rc, ips, cn = dns_q(name, res)
    if not ips and rc == -2 and res != RESOLVERS[1]:
        rc, ips, cn = dns_q(name, RESOLVERS[1])
    return rc, ips, cn

def main():
    t0 = time.time()
    try:
        print('RESOLV', open('/etc/resolv.conf').read().strip().replace('\n', ' | ')[:300])
    except Exception as e:
        print('RESOLVERR', e)
    print('HOST', socket.gethostname())
    for r in RESOLVERS:
        print('TRY', r, dns_q('worker0.production.wellbeing.priv', r))
    rcw, ipw, cnw = dns_q('zzqw%d.production.wellbeing.priv' % random.randint(1, 999), RESOLVERS[0])
    print('WILDCARD', rcw, ipw, cnw)

    WORDS = """svs svs-api svsapi voucher vouchers voucher-api voucher-service ecode ecodes ecode-api ecode-order ecode-order-api
merchant merchants merchant-api supplier suppliers supplier-api tango tango-api tango-service xoxodo xoxoday xoxo xoxoday-api
issuer issuing issue giftcard giftcards giftcard-api egift egiftcard storedvalue retailmeta retail-meta retailmeta-api
reward rewards reward-api reward-service recognition recognition-api smartpay rg rg-core rgcore rg-api rg-internal rg-internal-nlb rg-communicator
api api-internal internal internal-api backend gateway api-gateway admin console manage management partner partners
webhook webhooks outbound inbound auth authentication identity login sso idp oauth
user users member members scheme schemes catalog catalogs catalogue products product orders order checkout payments payment billing
notification notifications email mail sms queue sqs scheduler cron jobs temporal temporal-ui nats otel puppeteer pgread pgwrite pgadmin
redis postgres mysql mongo elastic search traefik thumbor thumbor-proxy snapshot-api snapshot-web snapshot wim whoami
worker workers worker-api sync syncer nfsyncer orchestrator indexer scorer reporter notifier slacker sender maker badger destroyer analyzer auditor localizer maintainer programmer piper
replicas replicas-admin replicas-analyzer replicas-app replicas-auditor replicas-badger replicas-console replicas-destroyer replicas-indexer replicas-live
replicas-localizer replicas-maintainer replicas-maker replicas-nfsyncer replicas-notifier replicas-orchestrator replicas-partner replicas-piper replicas-programmer
replicas-puppeteer replicas-reporter replicas-rg replicas-rg-communicator replicas-scheduler replicas-scorer replicas-sender replicas-slacker
replicas-snapshot-api replicas-snapshot-web replicas-sync replicas-syncer replicas-temporal replicas-temporal-ui replicas-wim
thirdparty thirdparty-internal thirdparty-internal-service thirdparty-service thirdparty-api thirdparty-internal-api thirdparty-integration
thirdparty-vouchers thirdparty-rewards integration integrations
first-party third-party rewards-gateway rewardsgateway rgw web app admin-api api-admin backoffice back-office superadmin super-admin
ops ops-console platform reports report analytics data etl deployment deploy ci cd registry docker k8s vault secrets config certificates certs pki ca
internal-tools tools monitor monitoring log logs tracing jaeger zipkin live link static assets content files cdn media video images blog help support status health metrics
grafana kibana prometheus jenkins gitlab""".split()

    SUF = ['.production.wellbeing.priv', '.wellbeing.priv', '.prod.wellbeing.priv', '.staging.wellbeing.priv',
           '.thirdparty.production.wellbeing.priv', '.internal.production.wellbeing.priv',
           '.svc.production.wellbeing.priv', '.production.internal.wellbeing.priv']
    cands = []
    for i in range(0, 65):
        cands.append('worker%d.production.wellbeing.priv' % i)
    for i in range(0, 17):
        cands.append('worker%d.wellbeing.priv' % i)
    for i in range(0, 9):
        cands.append('worker-%d.production.wellbeing.priv' % i)
    for w in WORDS:
        for s in SUF:
            cands.append(w + s)
    cands = list(dict.fromkeys(cands))

    def chk(n):
        rc, ips, cn = resolve(n)
        return n, rc, ips, cn
    hits = {}
    with ThreadPoolExecutor(max_workers=96) as ex:
        for n, rc, ips, cn in ex.map(chk, cands, chunksize=24):
            if ips or cn:
                hits[n] = (ips, cn)
    print('DNS N=%d HITS=%d ELAPSED=%.1f' % (len(cands), len(hits), time.time()-t0))
    for k in sorted(hits):
        print('D', k, ','.join(hits[k][0]) if hits[k][0] else ('CNAME:' + ','.join(hits[k][1])))
    print('DNSDONE %.1f' % (time.time()-t0))

    # ---- ALB host mapping ----
    IPS = ['10.32.11.93', '10.32.21.69', '10.32.31.219', '10.32.31.228']
    WB_HOSTS = list(dict.fromkeys(WORDS + ['app', 'admin', 'console', 'manage', 'auth', 'live', 'snapshot', 'snapshot-api',
        'static', 'assets', 'link', 'partner', 'help', 'sftp', 'thumbor', 'ssh-ca', 'bless', 'wellbeing', 'www', 'api',
        'staging', 'dev', 'qa', 'staging-api', 'uat', 'preprod', 'sandbox', 'demo', 'test']))
    def tls_get(ip, host, path='/', timeout=4.0, maxb=4000):
        try:
            ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
            raw = socket.create_connection((ip, 443), timeout)
            raw.settimeout(timeout)
            s = ctx.wrap_socket(raw, server_hostname=host)
            s.sendall(('GET %s HTTP/1.0\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\nConnection: close\r\n\r\n' % (path, host)).encode())
            b = b''
            while len(b) < maxb:
                try: c = s.recv(8192)
                except socket.timeout: break
                if not c: break
                b += c
            s.close()
            return b
        except Exception as e:
            return ('ERR %r' % (e,)).encode()

    def parse(b):
        if b.startswith(b'ERR'): return ('ERR', b.decode('utf8','replace')[:80], '', '')
        hdr, _, body = b.partition(b'\r\n\r\n')
        first = hdr.split(b'\r\n', 1)[0].decode('latin1', 'replace')
        m = re.match(r'HTTP/\S+\s+(\d+)', first)
        st = m.group(1) if m else '?'
        loc = ''
        mm = re.search(rb'^Location:\s*(.+)$', hdr, re.I | re.M)
        if mm: loc = mm.group(1).decode('latin1', 'replace').strip()
        ti = ''
        tt = re.search(rb'<title[^>]*>(.*?)</title>', body, re.I | re.S)
        if tt: ti = re.sub(r'\s+', ' ', tt.group(1).decode('utf8', 'replace')).strip()[:60]
        srv = ''
        ms = re.search(rb'^Server:\s*(.+)$', hdr, re.I | re.M)
        if ms: srv = ms.group(1).decode('latin1', 'replace').strip()[:40]
        h = hashlib.sha1(body[:2000]).hexdigest()[:8]
        return (st, loc[:100], ti, '%s len=%d sha=%s' % (srv, len(body), h))

    def probe_host(ip, host, path):
        b = tls_get(ip, host, path)
        return parse(b)

    # baselines
    base = {}
    for ip in IPS:
        b1 = probe_host(ip, 'zzwb-bogus.wb.rewardgateway.com', '/')
        b2 = probe_host(ip, 'zzwb-bogus.wb.rewardgateway.com', '/login')
        base[ip] = (b1, b2)
        print('BASE', ip, 'ROOT', b1, 'LOGIN', b2)

    def one(item):
        ip, h = item
        host = h + '.wb.rewardgateway.com'
        r1 = probe_host(ip, host, '/')
        r2 = probe_host(ip, host, '/login')
        return (ip, host, r1, r2)

    items = [(ip, h) for ip in IPS for h in WB_HOSTS]
    distinct = []
    with ThreadPoolExecutor(max_workers=48) as ex:
        for ip, host, r1, r2 in ex.map(one, items, chunksize=4):
            if r1 == base[ip][0] and r2 == base[ip][1]:
                continue
            distinct.append((ip, host, r1, r2))
            print('VH', ip, host, 'ROOT', r1, 'LOGIN', r2)
    print('ALB ITEMS=%d DISTINCT=%d' % (len(items), len(distinct)))

    # paths on distinct vhosts (dedupe host)
    seen = set()
    PATHS = ['/api', '/api/health', '/api/config', '/api/v1', '/graphql', '/swagger.json', '/swagger', '/openapi.json',
             '/v2/api-docs', '/actuator', '/actuator/health', '/metrics', '/health', '/healthz', '/robots.txt',
             '/.well-known/openid-configuration', '/admin', '/login', '/index.html', '/config.json', '/env', '/debug']
    for ip, host, r1, r2 in distinct[:40]:
        if host in seen: continue
        seen.add(host)
        outs = []
        for p in PATHS:
            rr = probe_host(ip, host, p)
            if rr[0] not in ('404', 'ERR') or rr[0] == 'ERR':
                outs.append('%s=%s|%s|%s' % (p, rr[0], rr[1], rr[2] or rr[3]))
        print('PATHS', host, ' ;; '.join(outs)[:1800])
    print('DONE %.1f' % (time.time()-t0))

main()
