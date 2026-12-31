import json, time, http.client, ssl, urllib.parse, base64, traceback

HOST = 'api.rewardgateway.net'
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
CH = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36'
ACC3 = 'application/vnd.rewardgateway+json;version=3.0'

CLIENTS = [
    ('wellbeing', 'yzFjuxH1pj36vjiat8YkYDANuzdCDm4WFJbruqG5'),
    ('connectplus_o365_production', 'dce868c6108390e58369c964d949bd2e'),
    ('e4d291', '200682950fbf2391c02301865b921d35'),
]
PIDS = [179, 118, 1, 2, 8, 10, 42, 52, 62, 65, 68, 72, 76, 80, 84, 85, 91, 93, 99, 105, 111, 117, 123, 127, 133, 135, 141, 144, 145, 146, 151, 152, 158, 159, 160, 167, 174, 176, 177, 185, 192]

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

def post_form(uri, data):
    body = urllib.parse.urlencode(data).encode()
    return hreq('POST', uri, {'Content-Type': 'application/x-www-form-urlencoded', 'Accept': ACC3}, body, timeout=30)

def main():
    for cid, csec in CLIENTS:
        stats = {}
        for pid in PIDS:
            s, hd, b = post_form('/auth/access_token', {'grant_type': 'partner', 'client_id': cid, 'client_secret': csec, 'partner_id': pid})
            key = (s, b[:70].decode('utf8', 'replace').replace('\n', ' ')[:60])
            stats[key] = stats.get(key, 0) + 1
            if s == 200:
                sc, sub = sc_of(b)
                print('OK|%s|pid=%d|%s|%s' % (cid, pid, sc, sub), flush=True)
        print('SUM|%s|%s' % (cid, json.dumps([[k[0], k[1], v] for k, v in stats.items()])[:500]), flush=True)

        # client_credentials with the credentials scope
        for lab, extra in [('cc_noscope', {}), ('cc_cred', {'scope': 'retail_meta.credentials.write'}),
                           ('cc_all', {'scope': 'scim.readOnly retail_meta.credentials.write'})]:
            d = {'grant_type': 'client_credentials', 'client_id': cid, 'client_secret': csec}
            d.update(extra)
            s, hd, b = post_form('/auth/access_token', d)
            sc, sub = sc_of(b)
            print('CC|%s|%s|%d|%s|%s' % (cid, lab, s, sc, b[:90].decode('utf8', 'replace').replace('\n', ' ')), flush=True)

    # partner 179 with X-On-Behalf-Of + credentials endpoint (see if error changes)
    s, hd, b = post_form('/auth/access_token', {'grant_type': 'partner', 'client_id': 'e4d291779a69fc2844db37dd30f463ec', 'client_secret': '200682950fbf2391c02301865b921d35', 'partner_id': 179})
    tok = ''
    try: tok = json.loads(b).get('access_token', '')
    except Exception: pass
    for lab, extra in [('xobo_cred', {'X-On-Behalf-Of': '00000000-0000-0000-0000-000000000000'}), ('plain', {})]:
        h = {'Authorization': 'Bearer ' + tok, 'Accept': ACC3}
        h.update(extra)
        s, hd, b = hreq('GET', '/v3/retailmeta/suppliers/1/credentials', h)
        print('E|%s|%d|%s' % (lab, s, b[:130].decode('utf8', 'replace').replace('\n', ' ')), flush=True)
    s, hd, b = hreq('GET', '/user/me', {'Authorization': 'Bearer ' + tok, 'Accept': ACC3, 'X-On-Behalf-Of': '00000000-0000-0000-0000-000000000000'})
    print('E|user_me_xobo|%d|%s' % (s, b[:130].decode('utf8', 'replace').replace('\n', ' ')), flush=True)
    print('DONE', flush=True)

try:
    main()
except Exception:
    print('EXC', traceback.format_exc()[-600:])
