import socket, struct, random, sys, time
from concurrent.futures import ThreadPoolExecutor

RES = []
for line in open('/etc/resolv.conf'):
    if line.startswith('nameserver'):
        RES.append(line.split()[1])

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

def dnsq(name, qtype=1, timeout=2.0):
    ns = RES[0]
    qid = random.randint(0, 65535)
    pkt = struct.pack('!HHHHHH', qid, 0x0100, 1, 0, 0, 0) + enc_name(name) + struct.pack('!HH', qtype, 1)
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(timeout)
    try:
        s.sendto(pkt, (ns, 53))
        data, _ = s.recvfrom(4096)
    except Exception:
        s.close()
        return -1, []
    s.close()
    try:
        rid, flags, qd, an, ns_, ar = struct.unpack('!HHHHHH', data[:12])
        rcode = flags & 0xF
        off = 12
        for _ in range(qd):
            _, off = parse_name(data, off); off += 4
        ans = []
        for _ in range(an):
            nm, off = parse_name(data, off)
            typ, cls, ttl, rdlen = struct.unpack('!HHIH', data[off:off+10]); off += 10
            if typ == 1 and rdlen == 4:
                ans.append('A:' + socket.inet_ntoa(data[off:off+4]))
            elif typ == 5:
                cn, _ = parse_name(data, off); ans.append('CN:' + cn.lower())
            elif typ == 12:
                cn, _ = parse_name(data, off); ans.append('PTR:' + cn.lower())
            off += rdlen
        return rcode, ans
    except Exception:
        return -2, []

SVC = '''accessrequest approvers authentication authorization checkout communications consent consentservice contentingestion contentingestionadapter decisionapi discounts egifts employeeassistant engagement favorites friendsandfamily globalbenefits integrations legaldocuments mediaembed members notifications programmesapi programmes recognitions recognitionsapi retailmeta rewards smartpay textgeneration tts transactions wallet wellbeing workdayapi decision legal media embed friends contacts invite invitations'''.split()

WORDS = '''rg-db rg-mysql rg-redis rg-api rg-admin rg-secrets rg-svs rg-internal rg-comm rg-oltp
rg-auth rg-authentication rg-authorization rg-accessrequest rg-approvers rg-checkout rg-communications rg-consent rg-contentingestion rg-contentingestionadapter rg-decisionapi rg-decision rg-discounts rg-egifts rg-employeeassistant rg-engagement rg-favorites rg-friendsandfamily rg-friends rg-globalbenefits rg-integrations rg-legaldocuments rg-legal rg-mediaembed rg-media rg-members rg-notifications rg-programmesapi rg-programmes rg-recognitions rg-recognitionsapi rg-recognition rg-retailmeta rg-rewards rg-smartpay rg-textgeneration rg-tts rg-transactions rg-wallet rg-wellbeing rg-workdayapi rg-workday'''.split() + \
'''bastion jump jumpbox vpn wireguard openvpn nat router switch dns bind unbound resolver ntp chrony ldap kerberos radius tacacs ansible salt puppet chef rundeck awx semaphore drone circleci teamcity bamboo octopus argocd argo spinnaker flux helm harbor quay minio ceph nfs smb samba zabbix nagios icinga librenms netbox phpipam snipeit glpi osticket zendesk freshdesk servicenow jira confluence sharepoint mattermost rocketchat matrix jitsi bigbluebutton turn coturn sip asterisk freeswitch ivr genesys twilio nexmo vonage messagebird infobip sinch kaleyra telesign smsgateway smtp mailhog mailgun postmark sendgrid ses mailchimp mandrill mailjet sparkpost postfix exim dovecot zimbra exchange owa autodiscover
elasticsearch opensearch kibana jaeger zipkin tempo loki promtail fluentd fluentbit filebeat logstash vector victoriametrics influxdb clickhouse timescale cassandra scylla cockroach hbase hdfs hadoop spark flink airflow prefect dagster luigi dbt zeppelin hue livy presto trino hive metabase superset redash tableau powerbi looker qlik grafana
kong tyk apigee mulesoft boomi wso2 gravitee krakend traefik envoy istio linkerd ambassador emissary oathkeeper ory keycloak gluu okta auth0 cas shibboleth simplesamlphp jumpcloud duosecurity yubico fido webauthn
sftp ftp tftp nextcloud owncloud seafile pydio fileserver fileshare nas san backup backups restic borg bacula veeam commvault netbackup rubrik cohesity datadog newrelic appdynamics dynatrace sentry rollbar bugsnag pagerduty opsgenie alertmanager
kafka zookeeper rabbitmq activemq artemis pulsar nats valkey keydb dragonfly memcached hazelcast ignite etcd nomad vault step-ca certbot acme pgp hsm thales entrust venafi
mysql mariadb percona postgres postgresql cockroachdb yugabyte db2 informix sybase sap hana salesforce netsuite sage xero quickbooks workday dayforce adp ceridian ukg cornerstone successfactors peoplesoft
payment payments pay adyen braintree stripe worldpay barclaycard cybersource paypal applepay googlepay klarna afterpay clearpay affirm amazonpay square verifone ingenico firstdata fiserv fis tsys globalpayments nuvei paysafe trustly truelayer openbanking modulr form3 starling wise revolut caxton currencycloud airwallex dlocal paddle gocardless
svs storedvalue stored-value wbi oltpgift oltp-gift giftcard giftcards gift-card egift egifts ecode ecodes ecards ecard voucher vouchers voucherify prepay prepaid tango tango-card xoxoday blackhawk tremendous tremendo ushake ishop getchoose pappy pappy-api reward-gateway rewards reward loyalty points credits credit balance balances
statuspage status uptime healthcheck health readiness liveness pingdom uptimerobot
stage staging uat test testing dev development demo sandbox qa preprod prod production live beta alpha rc'''.split()

ZONES = ['production.core.rg-cdn.net', 'production.aws.rewardgateway.net']

labels = set()
for w in WORDS:
    labels.add(w)
for s in SVC:
    labels.add(s)
    labels.add('rg-' + s)
    labels.add('rg-' + s + '-api')
    labels.add('rg-api-' + s)
    labels.add(s + '-api')
labels.add('tableau-2024-2-5')
labels.add('tableau')
labels.add('rg-tableau')
labels = sorted(labels)

wild = {}
for z in ZONES:
    rc, ans = dnsq('zzq%08x.%s' % (random.getrandbits(32), z))
    wild[z] = set(ans)
    print('WILD', z, rc, sorted(wild[z]))

jobs = [(lb + '.' + z, z, lb) for z in ZONES for lb in labels]
def chk(j):
    return dnsq(j[0])

t0 = time.time()
with ThreadPoolExecutor(max_workers=60) as ex:
    res = list(ex.map(chk, jobs))
print('Q', len(jobs), 'labels', len(labels), '%.1fs' % (time.time() - t0))

found = 0
iplist = set()
for (rc, ans), (full, z, lb) in zip(res, jobs):
    if rc == 0 and ans:
        if z.endswith('aws.rewardgateway.net') and set(ans) <= wild[z]:
            continue
        found += 1
        print('R', full, ' '.join(sorted(ans)))
        for a in ans:
            if a.startswith('A:'):
                iplist.add(a[2:])
print('FOUND', found)
for ip in sorted(iplist):
    rn = '.'.join(reversed(ip.split('.'))) + '.in-addr.arpa'
    rc, ans = dnsq(rn, 12)
    if ans:
        print('PTR', ip, ' '.join(ans))
print('DONE')
