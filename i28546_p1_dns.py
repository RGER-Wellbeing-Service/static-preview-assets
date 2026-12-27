import socket, struct, random, sys, time, os, subprocess
from concurrent.futures import ThreadPoolExecutor

RES = []
try:
    for line in open('/etc/resolv.conf'):
        if line.startswith('nameserver'):
            RES.append(line.split()[1])
except Exception as e:
    print('resolv err', e)
try:
    print('RESOLV', RES[:3], 'HOST', socket.gethostname())
except Exception as e:
    print('x', e)

def enc_name(n):
    out = b''
    for lbl in n.strip('.').split('.'):
        b = lbl.encode()
        out += bytes([len(b)]) + b
    return out + b'\x00'

def parse_name(buf, off):
    labels = []
    jumped = False
    orig = off
    while True:
        l = buf[off]
        if l == 0:
            off += 1
            break
        if (l & 0xC0) == 0xC0:
            ptr = struct.unpack('!H', buf[off:off+2])[0] & 0x3FFF
            if not jumped:
                orig = off + 2
            jumped = True
            off = ptr
            continue
        labels.append(buf[off+1:off+1+l].decode('latin1'))
        off += 1 + l
    if jumped:
        off = orig
    return '.'.join(labels), off

def dnsq(name, qtype=1, timeout=2.0, retries=0):
    ns = RES[0] if RES else '8.8.8.8'
    qid = random.randint(0, 65535)
    pkt = struct.pack('!HHHHHH', qid, 0x0100, 1, 0, 0, 0) + enc_name(name) + struct.pack('!HH', qtype, 1)
    for attempt in range(retries + 1):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(timeout)
        try:
            s.sendto(pkt, (ns, 53))
            data, _ = s.recvfrom(4096)
        except Exception:
            s.close()
            continue
        s.close()
        try:
            rid, flags, qd, an, ns_, ar = struct.unpack('!HHHHHH', data[:12])
            rcode = flags & 0xF
            off = 12
            for _ in range(qd):
                _, off = parse_name(data, off)
                off += 4
            ans = []
            for _ in range(an):
                nm, off = parse_name(data, off)
                typ, cls, ttl, rdlen = struct.unpack('!HHIH', data[off:off+10])
                off += 10
                if typ == 1 and rdlen == 4:
                    ans.append('A:' + socket.inet_ntoa(data[off:off+4]))
                elif typ == 5:
                    cn, _ = parse_name(data, off)
                    ans.append('CN:' + cn.lower())
                elif typ == 28 and rdlen == 16:
                    ans.append('AAAA:' + socket.inet_ntop(socket.AF_INET6, data[off:off+16]))
                off += rdlen
            return rcode, ans
        except Exception:
            return -2, []
    return -1, []

LABELS = '''rg-db rg-db1 rg-db2 rg-db01 rg-db02 rg-db-1 rg-db-2 rg-db-primary rg-db-replica rg-db-ro
rg-mysql rg-mysql1 rg-mysql2 rg-mysql-1 rg-mysql-2 rg-mysql-primary rg-mysql-replica rg-mysql-ro rg-mariadb
rg-redis rg-redis1 rg-redis2 rg-redis-1 rg-redis-2 rg-cache rg-caches rg-memcached rg-session rg-sessions
rg-postgres rg-postgresql rg-pg rg-pgadmin rg-mongo rg-mongodb rg-mssql rg-oracle rg-sql rg-sqlproxy rg-proxysql rg-dbproxy rg-pgbouncer
rg-api rg-api1 rg-api2 rg-api-v1 rg-api-v2 rg-api-internal rg-public-api rg-publicapi rg-partner-api rg-openapi rg-gateway rg-apigw rg-api-gateway rg-apigateway
rg-admin rg-adminer rg-phpmyadmin rg-pma rg-backoffice rg-back-office rg-portal rg-console rg-manage rg-management rg-cp rg-controlpanel
rg-secrets rg-secret rg-vault rg-kms rg-hsm rg-pci rg-audit rg-compliance rg-iam rg-auth rg-sso rg-oauth rg-oidc rg-identity rg-idp rg-login rg-saml rg-okta rg-cognito rg-ldap rg-ad rg-mfa
rg-svs rg-svs-api rg-svs-proxy rg-oltp rg-oltp-gift rg-oltpgift rg-oltp-gifts rg-storedvalue rg-stored-value rg-wbi rg-stored-value-api
rg-internal rg-int rg-intranet rg-internal-api rg-ext rg-external rg-corp rg-office
rg-comm rg-communicator rg-communication rg-eventbus rg-event rg-events rg-bus rg-sqs rg-sns rg-kafka rg-rabbitmq rg-mq rg-queue rg-queues
rg-worker rg-workers rg-consumer rg-consumers rg-producer rg-producers rg-job rg-jobs rg-scheduler rg-cron rg-task rg-tasks rg-batch rg-batchjobs
rg-reporting rg-report rg-reports rg-superset rg-rgsuperset rg-bi rg-analytics rg-tableau rg-metabase rg-looker rg-dw rg-etl rg-warehouse
rg-metadata rg-rgmetadata rg-rgmeta rg-emaildigest rg-email-digest rg-email rg-mail rg-mailer rg-smtp rg-notify rg-notification rg-notifications rg-sms rg-push rg-sparkpost rg-mandrill
rg-recognition rg-reward rg-rewards rg-redemption rg-redemptions rg-redeem
rg-voucher rg-vouchers rg-ecode rg-ecodes rg-e-code rg-e-codes rg-gift rg-gifts rg-giftcard rg-giftcards rg-card rg-cards rg-catalog rg-catalogue rg-inventory rg-stock rg-offer rg-offers rg-coupon rg-coupons rg-promo rg-promotion
rg-retail rg-retailmeta rg-retail-meta rg-supplier rg-suppliers rg-merchant rg-merchants rg-integration rg-integrations rg-webhook rg-webhooks
rg-order rg-orders rg-basket rg-checkout rg-payment rg-payments rg-pay rg-payments-api rg-wallet rg-balance rg-transaction rg-transactions rg-refund rg-refunds rg-payout rg-payouts rg-billing rg-invoice rg-invoices rg-fraud rg-risk
rg-account rg-accounts rg-member rg-members rg-user rg-users rg-customer rg-customers rg-profile rg-profiles rg-benefit rg-benefits rg-savings rg-engagement rg-segment rg-segmentation rg-smartpay rg-payroll rg-payrolls
rg-svs-db rg-svs-mysql rg-svs-redis rg-gift-oltp rg-giftcard-oltp rg-auth-service rg-core rg-core-api rg-core-db rg-core-web rg-web rg-www rg-app rg-mobile rg-frontend rg-backend rg-service rg-services
rg-static rg-assets rg-media rg-content rg-cms rg-docs rg-doc rg-wiki rg-uploads rg-ugc rg-images rg-image rg-thumbor rg-thumb rg-ocr rg-creative
rg-proxy rg-lb rg-alb rg-nlb rg-nat rg-nginx rg-haproxy rg-envoy rg-traefik rg-edge rg-cdn rg-waf
rg-sftp rg-ftp rg-bastion rg-jump rg-jumpbox rg-vpn rg-tunnel rg-ssh
rg-git rg-gitlab rg-github rg-jenkins rg-gocd rg-ci rg-cd rg-build rg-deploy rg-registry rg-docker rg-nexus rg-artifactory rg-sonar rg-sonarqube rg-consul rg-nomad rg-terraform rg-ansible rg-rancher rg-k8s rg-kube rg-eks rg-ecs rg-swarm
rg-monitor rg-monitoring rg-grafana rg-prometheus rg-kibana rg-logstash rg-logs rg-logging rg-log rg-sentry rg-alert rg-alerts rg-nagios rg-zabbix rg-wazuh rg-cacti rg-status rg-health rg-healthcheck
rg-test rg-testing rg-staging rg-uat rg-dev rg-sandbox rg-qa rg-preprod rg-prod rg-prod-1 rg-primary rg-secondary rg-dr rg-backup rg-backups
rg-elastic rg-elasticsearch rg-es rg-opensearch rg-search rg-solr
rg-zk rg-zookeeper rg-etcd rg-nats rg-pulsar rg-activemq
rg-ai rg-ml rg-chat rg-feed rg-recommendation rg-personalization rg-ads rg-ad rg-lms rg-skill rg-training
rg-dxrwg rg-20x rg-1822 rg-easy rg-easysaver rg-connect rg-connectplus rg-edenred rg-cashback rg-edps rg-eds rg-fps rg-bacs rg-sepa rg-currency rg-fx rg-tax rg-vat
api admin app auth cache cdn core db email emaildigest es gateway internal mail metadata metadata-api mysql nginx pma postgres proxy queue rabbitmq redis reporting rgmetadata rgmeta search smtp sso static status svs svs-api voucher web www
rgsuperset rgreporting rg-reporting-prod rg-api-prod'''.split()

ZONES = ['production.core.rg-cdn.net', 'production.aws.rewardgateway.net']

# wildcard probes
wild = {}
for z in ZONES:
    for i in range(2):
        r = 'zzq%08x.%s' % (random.getrandbits(32), z)
        rc, ans = dnsq(r)
        print('WILD', r, rc, ans[:4])
        wild[z] = (rc, ans)

jobs = []
for z in ZONES:
    for lb in LABELS:
        jobs.append((lb + '.' + z, z, lb))

res = [None] * len(jobs)
def chk(i):
    full, z, lb = jobs[i]
    return dnsq(full)

t0 = time.time()
with ThreadPoolExecutor(max_workers=40) as ex:
    for i, r in enumerate(ex.map(chk, range(len(jobs)))):
        res[i] = r
print('Q', len(jobs), 'in %.1fs' % (time.time() - t0))

found = 0
for i, (rc, ans) in enumerate(res):
    full, z, lb = jobs[i]
    if rc == 0 and ans:
        wa = wild[z][1]
        if ans == wa:
            continue
        found += 1
        print('R', full, ' '.join(ans))
print('FOUND', found)
print('DONE')
