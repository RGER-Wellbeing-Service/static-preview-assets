#!/usr/bin/env python3
# i31371 probe4: test connect to saved RO server + enumerate node children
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
P('LOGIN ok toklen=%d' % len(tok))

# 1) connect
st, hs, b = req('POST', '/browser/server/connect/1/1', H, b'')
P('CONNECT1 st=%s %s' % (st, js(b)[:600]))
# 2) server node info
st, hs, b = req('GET', '/browser/server/nodes/1/1', H)
P('SNODES st=%s %s' % (st, js(b)[:600]))
# 3) try children of server node (databases)
for ep in ['/browser/nodes/1/1/1/', '/browser/nodes/1/1/', '/browser/server/nodes/1/1/', '/browser/server/1/1/databases/']:
    for meth in ('POST', 'GET'):
        try:
            st, hs, b = req(meth, ep, H, b'{"children":true}' if meth == 'POST' else None)
            P('%s %s st=%s %s' % (meth, ep, st, js(b)[:300]))
        except Exception as e:
            P('%s %s EXC %r' % (meth, ep, e))
# 4) simple connect status / server version endpoints
for ep in ['/browser/server/status/1/1', '/browser/server/version/1/1']:
    try:
        st, hs, b = req('GET', ep, H)
        P('GET %s st=%s %s' % (ep, st, js(b)[:200]))
    except Exception as e:
        P('GET %s EXC %r' % (ep, e))

txt = '\n'.join(OUT)
print('LEN', len(txt)); print('ZB64 ' + base64.b64encode(zlib.compress(txt.encode('utf8','replace'), 9)).decode(), flush=True)
