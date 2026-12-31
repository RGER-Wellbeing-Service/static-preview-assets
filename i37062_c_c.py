import json, base64, zlib, http.client, urllib.request, urllib.parse, ssl

OUT = {}
ctx = ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
HOST='api.rewardgateway.net'

def post_form(path, params):
    body = urllib.parse.urlencode(params).encode()
    r = urllib.request.Request('https://%s%s' % (HOST, path), data=body, method='POST',
        headers={'Content-Type':'application/x-www-form-urlencoded','Accept':'application/vnd.rewardgateway+json;version=3.0'})
    try:
        with urllib.request.urlopen(r, timeout=30, context=ctx) as resp:
            return resp.status, resp.read(400000).decode('utf8','replace')
    except Exception as e:
        return -1, repr(e)[:200]

st, body = post_form('/auth/access_token', {'grant_type':'partner','client_id':'e4d291779a69fc2844db37dd30f463ec','client_secret':'200682950fbf2391c02301865b921d35','partner_id':'179'})
T=json.loads(body).get('access_token','')
OUT['toklen']=len(T)

def raw_get(path, auth=True):
    c = http.client.HTTPSConnection(HOST, 443, timeout=30, context=ctx)
    h = {'Accept':'application/vnd.rewardgateway+json;version=3.0','User-Agent':'curl/8.5.0'}
    if auth and T: h['Authorization']='Bearer '+T
    try:
        c.request('GET', path, headers=h)
        r = c.getresponse(); b = r.read(400000).decode('utf8','replace')
        hd = {k:v for k,v in r.getheaders() if k.lower() in ('location','content-type','content-length','server','www-authenticate')}
        return r.status, hd, b[:400]
    except Exception as e:
        return -1, {}, repr(e)[:200]
    finally:
        try: c.close()
        except Exception: pass

def follow(loc):
    u=urllib.parse.urlsplit(loc)
    path=u.path or '/'
    if u.query: path += '?'+u.query
    return raw_get(path, True)

for k,p,a in [
 ('scim_valid','/8bc011d8-ee32-4270-a26f-b7fb417968f1/scim/v2/Users?startIndex=1&count=1',True),
 ('trav_scim2','/x/../scim/v2/Users?startIndex=1&count=1',True),
 ('groups','/scim/v2/Groups',True),
 ('lookup','/lookup-scopes',True),
 ('me','/me',True),
]:
    s,hd,b = raw_get(p,a)
    OUT[k]={'s':s,'h':hd,'b':b[:300]}
    if s in (301,302) and 'Location' in hd:
        OUT[k+'_follow']=dict(follow(hd['Location']), b=(follow(hd['Location'])[2][:300]))

raw = json.dumps(OUT, default=str).encode()
print('OUTB64:' + base64.b64encode(zlib.compress(raw, 9)).decode())
