#!/usr/bin/env python3
# i31371 probe3: inspect pgAdmin JS for connect / nodes / query tool endpoints
import http.client, json, re, urllib.parse, zlib, base64, sys

IP = '10.32.162.122'
EMAIL = 'movespring.pgadmin@rewardgateway.com'
PWD = 'sjbixlKB9OW79cl'
OUT = []

def P(*a):
    OUT.append(' '.join(str(x) for x in a))

def req(method, path, headers=None, body=None, timeout=30):
    conn = http.client.HTTPConnection(IP, 80, timeout=timeout)
    conn.request(method, path, body=body, headers=headers or {})
    r = conn.getresponse()
    data = r.read()
    hs = r.getheaders()
    conn.close()
    return r.status, hs, data

def get_cookie(hs, cur=None):
    for k, v in hs:
        if k.lower() == 'set-cookie' and v.startswith('pga4_session='):
            return v.split(';')[0]
    return cur

try:
    st, hs, body = req('GET', '/login')
    ck = get_cookie(hs)
    m = re.search(rb'"csrfToken":\s*"([^"]+)"', body)
    csrf = m.group(1).decode()
    form = 'csrf_token=%s&email=%s&password=%s&language=en&internal_button=Login' % (
        urllib.parse.quote(csrf, safe=''), urllib.parse.quote(EMAIL, safe=''), urllib.parse.quote(PWD, safe=''))
    hdr = {'Content-Type': 'application/x-www-form-urlencoded', 'Content-Length': str(len(form))}
    if ck: hdr['Cookie'] = ck
    st, hs, body = req('POST', '/authenticate/login', hdr, form)
    ck2 = get_cookie(hs, ck)
    P('LOGIN st=%d ck=%s' % (st, bool(ck2)))

    st, hs, html = req('GET', '/browser/', {'Cookie': ck2})
    h = html.decode('utf8', 'replace')
    P('BROWSER st=%d len=%d' % (st, len(h)))
    srcs = re.findall(r'<script[^>]+src="([^"]+)"', h)
    for s in srcs: P('  SRC', s[:200])

    targets = [s for s in srcs if 'browser' in s or 'utils' in s or 'sqleditor' in s or 'generated' in s]
    keys = [b'/connect', b'server/connect', b'sqleditor', b'query_tool', b'/nodes', b'transaction', b'start_query', b'fetch_nodes', b'csrf_token']
    for s in targets[:25]:
        try:
            st2, hs2, jb = req('GET', s if s.startswith('/') else '/' + s, {'Cookie': ck2}, timeout=30)
            P('  JS %s st=%s len=%d' % (s[:120], st2, len(jb)))
            for k in keys:
                idx = 0
                cnt = 0
                while cnt < 4:
                    i = jb.find(k, idx)
                    if i < 0: break
                    snip = jb[max(0,i-70):i+120].decode('utf8','replace').replace('\n',' ')
                    P('    KW %s :: %s' % (k.decode(), snip[:220]))
                    idx = i + len(k); cnt += 1
        except Exception as e:
            P('  JSERR', s[:80], repr(e)[:100])
except Exception as e:
    P('EXC', repr(e))

txt = '\n'.join(OUT)
print('LEN', len(txt))
print('ZB64 ' + base64.b64encode(zlib.compress(txt.encode('utf8', 'replace'), 9)).decode(), flush=True)
