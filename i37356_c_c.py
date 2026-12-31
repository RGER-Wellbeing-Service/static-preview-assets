import json, time, http.client, ssl, urllib.parse, base64, traceback

HOST = 'api.rewardgateway.net'
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
CH = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36'
ACC3 = 'application/vnd.rewardgateway+json;version=3.0'
GOC = ('e4d291779a69fc2844db37dd30f463ec', '200682950fbf2391c02301865b921d35')
WB = ('wellbeing', 'yzFjuxH1pj36vjiat8YkYDANuzdCDm4WFJbruqG5')
CP = ('connectplus_o365_production', 'dce868c6108390e58369c964d949bd2e')

def hreq(method, uri, headers=None, body=None, timeout=25, host=HOST):
    try:
        c = http.client.HTTPSConnection(host, 443, timeout=timeout, context=CTX)
        c.putrequest(method, uri, skip_host=True, skip_accept_encoding=True)
        h = {'Host': host, 'User-Agent': CH}
        if headers: h.update(headers)
        for k, v in h.items(): c.putheader(k, v)
        if body is not None: c.putheader('Content-Length', str(len(body)))
        c.endheaders()
        if body: c.send(body)
        r = c.getresponse()
        b = r.read(200000)
        hd = {k.lower(): v for k, v in r.getheaders()}
        c.close()
        return r.status, hd, b
    except Exception as e:
        return -1, {}, repr(e).encode()[:160]

def sc_of(b):
    try:
        j = json.loads(b); t = j.get('access_token', '')
        p = t.split('.')[1]; p += '=' * (-len(p) % 4)
        c = json.loads(base64.urlsafe_b64decode(p))
        return c.get('scopes'), c.get('sub')
    except Exception:
        return None, None

def post_form(uri, data, wait=2.0):
    body = urllib.parse.urlencode(data).encode()
    time.sleep(wait)
    return hreq('POST', uri, {'Content-Type': 'application/x-www-form-urlencoded', 'Accept': ACC3}, body, timeout=30)

def main():
    # 1) goc partner 179 sanity
    s, hd, b = post_form('/auth/access_token', {'grant_type': 'partner', 'client_id': GOC[0], 'client_secret': GOC[1], 'partner_id': 179})
    sc, sub = sc_of(b)
    print('GOC|%d|%s|%s|%s' % (s, sc, sub, b[:90].decode('utf8','replace').replace('\n',' ')), flush=True)
    if s == 429:
        time.sleep(30)
        s, hd, b = post_form('/auth/access_token', {'grant_type': 'partner', 'client_id': GOC[0], 'client_secret': GOC[1], 'partner_id': 179})
        sc, sub = sc_of(b)
        print('GOC2|%d|%s|%s|%s' % (s, sc, sub, b[:90].decode('utf8','replace').replace('\n',' ')), flush=True)
    tok = ''
    try: tok = json.loads(b).get('access_token', '')
    except Exception: pass

    # 2) other clients: partner grant (pid 179) + client_credentials with cred scope
    for tag, (cid, csec) in [('WB', WB), ('CP', CP)]:
        s, hd, b = post_form('/auth/access_token', {'grant_type': 'partner', 'client_id': cid, 'client_secret': csec, 'partner_id': 179})
        sc, sub = sc_of(b)
        print('P|%s|%d|%s|%s' % (tag, s, sc, b[:110].decode('utf8','replace').replace('\n',' ')), flush=True)
        if s == 200 and sc and 'retail_meta.credentials.write' in str(sc):
            print('HITPARTNER|%s' % tag)
        s, hd, b = post_form('/auth/access_token', {'grant_type': 'client_credentials', 'client_id': cid, 'client_secret': csec, 'scope': 'retail_meta.credentials.write'})
        sc, sub = sc_of(b)
        print('CC|%s|%d|%s|%s' % (tag, s, sc, b[:110].decode('utf8','replace').replace('\n',' ')), flush=True)

    # 3) xobo header with goc token
    if tok:
        s, hd, b = hreq('GET', '/user/me', {'Authorization': 'Bearer ' + tok, 'Accept': ACC3, 'X-On-Behalf-Of': '00000000-0000-0000-0000-000000000000'})
        print('E|user_me_xobo|%d|%s' % (s, b[:130].decode('utf8','replace').replace('\n',' ')), flush=True)
        s, hd, b = hreq('GET', '/v3/retailmeta/suppliers/1/credentials', {'Authorization': 'Bearer ' + tok, 'Accept': ACC3, 'X-On-Behalf-Of': '00000000-0000-0000-0000-000000000000'})
        print('E|xobo_cred|%d|%s' % (s, b[:130].decode('utf8','replace').replace('\n',' ')), flush=True)
    print('DONE', flush=True)

try:
    main()
except Exception:
    print('EXC', traceback.format_exc()[-600:])
