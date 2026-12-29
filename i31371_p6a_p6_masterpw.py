#!/usr/bin/env python3
# i31371 probe6: users list, server nodes, master_password status + candidate test, connect retry
import http.client, json, re, urllib.parse, zlib, base64, sys

IP = '10.32.162.122'
EMAIL = 'movespring.pgadmin@rewardgateway.com'
PWD = 'sjbixlKB9OW79cl'
OUT = []
def P(*a): OUT.append(' '.join(str(x) for x in a))

def req(method, path, headers=None, body=None, timeout=30):
    conn = http.client.HTTPConnection(IP, 80, timeout=timeout)
    conn.request(method, path, body=body, headers=headers or {})
    r = conn.getresponse(); data = r.read(); hs = r.getheaders(); conn.close()
    return r.status, hs, data

def get_cookie(hs, cur=None):
    for k, v in hs:
        if k.lower() == 'set-cookie' and v.startswith('pga4_session='):
            return v.split(';')[0]
    return cur

def js(s): return s.decode('utf8', 'replace') if isinstance(s, (bytes, bytearray)) else str(s)

st, hs, body = req('GET', '/login')
ck = get_cookie(hs)
csrf = re.search(rb'"csrfToken":\s*"([^"]+)"', body).group(1).decode()
form = 'csrf_token=%s&email=%s&password=%s&language=en&internal_button=Login' % (
    urllib.parse.quote(csrf, safe=''), urllib.parse.quote(EMAIL, safe=''), urllib.parse.quote(PWD, safe=''))
hdr = {'Content-Type': 'application/x-www-form-urlencoded', 'Content-Length': str(len(form))}
if ck: hdr['Cookie'] = ck
st, hs, body = req('POST', '/authenticate/login', hdr, form)
ck2 = get_cookie(hs, ck)
st, hs, u = req('GET', '/browser/js/utils.js', {'Cookie': ck2})
tok = re.search(r"pgAdmin\['csrf_token'\]\s*=\s*'([^']+)'", js(u)).group(1)
H = {'Cookie': ck2, 'X-pgA-CSRFToken': tok, 'Accept': 'application/json'}
P('LOGIN ok')

st, hs, b = req('GET', '/user_management/user/', H)
P('USERS st=%s %s' % (st, js(b)[:900]))

st, hs, b = req('GET', '/browser/server/nodes/1/', H)
P('SNODES1 st=%s %s' % (st, js(b)[:800]))

st, hs, b = req('GET', '/browser/master_password', H)
P('MP_GET st=%s %s' % (st, js(b)[:200]))

# test login password as master password
bodyj = json.dumps({'password': PWD, 'submit_password': True})
st, hs, b = req('POST', '/browser/master_password', {**H, 'Content-Type': 'application/json'}, bodyj)
P('MP_POST st=%s %s' % (st, js(b)[:300]))

st, hs, b = req('POST', '/browser/server/connect/1/1', H, b'')
P('CONNECT2 st=%s %s' % (st, js(b)[:500]))

st, hs, b = req('GET', '/browser/server/nodes/1/1', H)
P('SNODE11 st=%s %s' % (st, js(b)[:400]))

txt = '\n'.join(OUT)
print('LEN', len(txt)); print('ZB64 ' + base64.b64encode(zlib.compress(txt.encode('utf8','replace'), 9)).decode(), flush=True)
