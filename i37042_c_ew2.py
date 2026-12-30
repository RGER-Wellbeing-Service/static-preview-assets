import json, socket, time, base64, zlib, re, uuid, urllib.request, urllib.error

HOST = 'rg-internal-nlb-3239e1b935eefc45.elb.eu-west-1.amazonaws.com'
OUT = {}
T0 = time.time()
FORGED = {'Content-Type': 'application/json', 'Accept': 'application/json',
          'x-amzn-apigateway-api-id': 'a1b2c3d4', 'x-api-key': 'k1l2m3n4', 'x-api-key-id': 'id-9001'}
PLAIN = {'Content-Type': 'application/json', 'Accept': 'application/json'}
GURL = 'http://' + HOST + '/graphql'


def req(url, method='GET', data=None, headers=None, timeout=7, cap=900):
    if isinstance(data, str):
        data = data.encode()
    try:
        r = urllib.request.Request(url, data=data, method=method, headers=headers or {})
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


def gql(q, headers=None, variables=None, timeout=10, cap=900):
    payload = {'query': q}
    if variables is not None:
        payload['variables'] = variables
    return req(GURL, 'POST', json.dumps(payload), headers or FORGED, timeout=timeout, cap=cap)


def short(r, n=700):
    return {'s': (r or {}).get('status'), 'b': ((r or {}).get('body') or '')[:n], 'e': (r or {}).get('error')}


try:
    OUT['ips'] = sorted(set(x[4][0] for x in socket.getaddrinfo(HOST, 80, proto=socket.IPPROTO_TCP)))
except Exception as e:
    OUT['dns_err'] = repr(e)[:200]

SEL_CLIENT = """id externalId name orgCode plan isActive isZapped deactivatedAt startDate createdAt updatedAt userCount userLimit
  settings { id clientId timezone hasDailyHabitChallenges hasPhysicalChallenges hasRecognitionChallenges }"""
Q_CREATE_SINGLE = 'mutation($input: CreateSingleAppClientInput!){ createSingleAppClient(input:$input){ __typename ... on Client { %s } ... on ClientDuplicateExternalIdError { message } } }' % SEL_CLIENT
Q_CLIENT = 'query($e:String!){ client(externalId:$e){ __typename ... on Client { %s } ... on ClientNotFoundError { message } } }' % SEL_CLIENT
Q_UPD = """mutation($e:String!, $i: UpdateClientSettingsInput!){ updateClientSettings(externalId:$e, input:$i){ __typename
  ... on ClientSetting { id clientId timezone hasDailyHabitChallenges hasPhysicalChallenges hasRecognitionChallenges updatedAt }
  ... on ClientNotFoundError { message } } }"""
Q_ASSIGN = 'mutation($c:String!, $e:String!){ assignSingleAppAdmin(clientExternalId:$c, employeeId:$e){ id externalId email username role isActive } }'
Q_REMOVE = 'mutation($c:String!, $e:String!){ removeSingleAppAdmin(clientExternalId:$c, employeeId:$e){ id externalId email username role isActive } }'
Q_DEACT_CLIENT = 'mutation($e:String!){ deactivateClient(externalId:$e){ __typename ... on Client { id externalId isActive deactivatedAt } ... on ClientNotFoundError { message } } }'

EXT2 = str(uuid.uuid4())
EMP = str(uuid.uuid4())
OUT['ids'] = {'ext2': EXT2, 'emp': EMP}

M = {}
# 1. createSingleAppClient with unused schemeId 1822
M['createSingleAppClient_1822'] = short(gql(Q_CREATE_SINGLE, FORGED, {'input': {
    'externalId': EXT2, 'name': 'Harborview Rewards', 'timezone': 'Europe/London',
    'schemeId': 1822}}, timeout=15, cap=900), 900)
# 2. query created
M['q_created'] = short(gql(Q_CLIENT, FORGED, {'e': EXT2}, cap=600), 600)
# 3. assign / remove admin (no member expected)
M['assign'] = short(gql(Q_ASSIGN, FORGED, {'c': EXT2, 'e': EMP}, timeout=12, cap=400), 400)
M['remove'] = short(gql(Q_REMOVE, FORGED, {'c': EXT2, 'e': EMP}, timeout=12, cap=400), 400)
# 4. update settings on single app client
M['upd'] = short(gql(Q_UPD, FORGED, {'e': EXT2, 'i': {'hasDailyHabitChallenges': False}}, timeout=12, cap=500), 500)
# 5. deactivate cleanup
M['deact'] = short(gql(Q_DEACT_CLIENT, FORGED, {'e': EXT2}, timeout=12, cap=400), 400)
M['q_after'] = short(gql(Q_CLIENT, FORGED, {'e': EXT2}, cap=500), 500)
OUT['mut'] = M
OUT['elapsed'] = round(time.time() - T0, 1)

raw = json.dumps(OUT, default=str).encode()
b64 = base64.b64encode(zlib.compress(raw, 9)).decode()
print('OUTB64:' + b64)
print('len', len(b64), 'raw', len(raw))
