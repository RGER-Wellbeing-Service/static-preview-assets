import json, base64, zlib, http.client, ssl
import urllib.parse as UP

HOST = 'api.rewardgateway.net'
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
OUT = {}

CID = 'e4d291779a69fc2844db37dd30f463ec'
CSEC = '200682950fbf2391c02301865b921d35'
V3_ACC = 'application/vnd.rewardgateway+json;version=3.0'
JSON_ACC = 'application/json'
CHROME = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36'


def req(method, path, headers=None, body=None, timeout=25):
    try:
        c = http.client.HTTPSConnection(HOST, 443, timeout=timeout, context=CTX)
        h = {'User-Agent': CHROME}
        if headers:
            h.update(headers)
        c.request(method, path, body=body, headers=h)
        r = c.getresponse()
        b = r.read(300000)
        hd = {}
        for k, v in r.getheaders():
            lk = k.lower()
            if lk in ('server', 'content-type', 'content-length', 'location'):
                hd[lk] = v
        c.close()
        return r.status, hd, b
    except Exception as e:
        return -1, {}, repr(e).encode()[:200]


def rec(s, hd, b, blen=300):
    r = {'s': s}
    if hd.get('location'):
        r['loc'] = hd['location'][:200]
    if hd.get('server'):
        r['srv'] = hd['server'][:40]
    if hd.get('content-type'):
        r['ct'] = hd['content-type'][:60]
    r['n'] = len(b)
    if b:
        r['b'] = b[:blen].decode('utf8', 'replace')
    return r


body = UP.urlencode({'grant_type': 'partner', 'client_id': CID, 'client_secret': CSEC,
                     'partner_id': '179'}).encode()
s, hd, b = req('POST', '/auth/access_token',
               {'Content-Type': 'application/x-www-form-urlencoded', 'Accept': V3_ACC}, body)
TOK = ''
try:
    j = json.loads(b); TOK = j.get('access_token', '')
    OUT['auth'] = {'s': s, 'toklen': len(TOK), 'exp': j.get('expires_in')}
except Exception:
    OUT['auth'] = rec(s, hd, b, 150)

AH = {'Authorization': 'Bearer ' + TOK}

paths = [
    ('rm_sup', '/v3/retailmeta/suppliers', JSON_ACC, True),
    ('rm_sup1', '/v3/retailmeta/suppliers/1', JSON_ACC, True),
    ('rm_cred', '/v3/retailmeta/suppliers/1/credentials', JSON_ACC, True),
    ('me', '/me', JSON_ACC, True),
    ('lsc', '/helpers/lookup-scopes?scopes=scim.readOnly', JSON_ACC, True),
    ('lsc_bare', '/helpers/lookup-scopes', JSON_ACC, True),
    ('lc', '/helpers/lookup-client?clientId=' + CID, JSON_ACC, True),
    ('rm_cred_v3', '/v3/retailmeta/suppliers/1/credentials', V3_ACC, True),
    ('rm_sup_v3', '/v3/retailmeta/suppliers', V3_ACC, True),
]
for nm, p, acc, auth in paths:
    hh = {'Accept': acc}
    if auth:
        hh.update(AH)
    s, hd, b = req('GET', p, hh)
    OUT[nm] = rec(s, hd, b, 300)

# no-token baselines (chrome UA)
for nm, p in (('nt_rm_cred', '/v3/retailmeta/suppliers/1/credentials'),
              ('nt_rm_sup', '/v3/retailmeta/suppliers')):
    s, hd, b = req('GET', p, {'Accept': JSON_ACC})
    OUT[nm] = rec(s, hd, b, 200)

# scim metadata with chrome UA (recheck all four + groups)
for nm, p in (('spc', '/scim/v2/ServiceProviderConfig'), ('schemas', '/scim/v2/Schemas'),
              ('rtypes', '/scim/v2/ResourceTypes'), ('groups', '/scim/v2/Groups')):
    s, hd, b = req('GET', p, dict(AH, Accept='application/scim+json'))
    OUT['s_' + nm] = rec(s, hd, b, 80)

raw = json.dumps(OUT, default=str).encode()
b64 = base64.b64encode(zlib.compress(raw, 9)).decode()
print('B64LEN %d RAW %d' % (len(b64), len(raw)), flush=True)
CH = 1000
for i in range(0, len(b64), CH):
    print('CHUNK%d|%s' % (i // CH, b64[i:i + CH]), flush=True)