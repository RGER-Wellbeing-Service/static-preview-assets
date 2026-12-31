import json, time, http.client, ssl, traceback

HOST = 'api.rewardgateway.net'
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
CH = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36'
PYUA = 'Python-urllib/3.11'
ACC3 = 'application/vnd.rewardgateway+json;version=3.0'
ACC2 = 'application/vnd.rewardgateway+json;version=2.0'
CID = 'e4d291779a69fc2844db37dd30f463ec'
CSEC = '200682950fbf2391c02301865b921d35'
T0 = time.time()

# (label, method, uri, accept)
ITEMS = [
    ('v3_sup', 'GET', '/v3/retailmeta/suppliers', ACC3),
    ('v3_sup1', 'GET', '/v3/retailmeta/suppliers/1', ACC3),
    ('v3_cred', 'GET', '/v3/retailmeta/suppliers/1/credentials', ACC3),
    ('v3_svc', 'GET', '/v3/retailmeta/suppliers/1/services', ACC3),
    ('v3_sch', 'GET', '/v3/retailmeta/schemas', ACC3),
    ('v3_prod', 'GET', '/v3/retailmeta/suppliers/1/products', ACC3),
    ('v3_supcred', 'GET', '/v3/retailmeta/suppliers/credentials', ACC3),
    ('v3_cred_put', 'PUT', '/v3/retailmeta/suppliers/1/credentials', ACC3),
    # older versions
    ('v1_cred', 'GET', '/v1/retailmeta/suppliers/1/credentials', ACC3),
    ('v1_sup', 'GET', '/v1/retailmeta/suppliers', ACC3),
    ('v2_cred', 'GET', '/v2/retailmeta/suppliers/1/credentials', ACC3),
    ('v2_sup', 'GET', '/v2/retailmeta/suppliers', ACC3),
    ('v4_cred', 'GET', '/v4/retailmeta/suppliers/1/credentials', ACC3),
    ('v4_sup', 'GET', '/v4/retailmeta/suppliers', ACC3),
    ('nover_cred', 'GET', '/retailmeta/suppliers/1/credentials', ACC3),
    ('nover_sup', 'GET', '/retailmeta/suppliers', ACC3),
    ('nover_cred_a2', 'GET', '/retailmeta/suppliers/1/credentials', ACC2),
    # internal / admin prefixes
    ('int_sup', 'GET', '/internal/retailmeta/suppliers', ACC3),
    ('int_cred', 'GET', '/internal/retailmeta/suppliers/1/credentials', ACC3),
    ('int_v3_sup', 'GET', '/internal/v3/retailmeta/suppliers', ACC3),
    ('int_v3_cred', 'GET', '/internal/v3/retailmeta/suppliers/1/credentials', ACC3),
    ('adm_sup', 'GET', '/admin/retailmeta/suppliers', ACC3),
    ('adm_cred', 'GET', '/admin/retailmeta/suppliers/1/credentials', ACC3),
    ('adm_v3_sup', 'GET', '/admin/v3/retailmeta/suppliers', ACC3),
    ('adm_v3_cred', 'GET', '/admin/v3/retailmeta/suppliers/1/credentials', ACC3),
    ('v3int_sup', 'GET', '/v3/internal/retailmeta/suppliers', ACC3),
    ('v3adm_cred', 'GET', '/v3/admin/retailmeta/suppliers/1/credentials', ACC3),
    ('api_v3_cred', 'GET', '/api/v3/retailmeta/suppliers/1/credentials', ACC3),
    # alt grammar
    ('v3_cred_noslash', 'GET', '/v3/retailmeta/suppliers/1/credential', ACC3),
    ('v3_keys', 'GET', '/v3/retailmeta/suppliers/1/keys', ACC3),
    ('v3_secrets', 'GET', '/v3/retailmeta/suppliers/1/secrets', ACC3),
    ('v3_cred0', 'GET', '/v3/retailmeta/suppliers/0/credentials', ACC3),
    # helpers refs
    ('lsc', 'GET', '/helpers/lookup-scopes?scopes=scim.readOnly', ACC3),
    ('me', 'GET', '/me', ACC3),
    # scim state check
    ('scim', 'GET', '/scim/v2/ServiceProviderConfig', ACC3),
]


def hreq(method, uri, headers=None, body=None, timeout=20):
    try:
        c = http.client.HTTPSConnection(HOST, 443, timeout=timeout, context=CTX)
        c.putrequest(method, uri, skip_host=True, skip_accept_encoding=True)
        h = {'Host': HOST, 'User-Agent': CH}
        if headers:
            h.update(headers)
        for k, v in h.items():
            c.putheader(k, v)
        if body is not None:
            c.putheader('Content-Length', str(len(body)))
        c.endheaders()
        if body:
            c.send(body)
        r = c.getresponse()
        b = r.read(100000)
        hd = {k.lower(): v for k, v in r.getheaders()}
        c.close()
        return r.status, hd, b
    except Exception as e:
        return -1, {}, repr(e).encode()[:200]


def tag(s, hd, b):
    t = b.decode('utf8', 'replace')
    if 'Provided scopes cannot satisfy' in t:
        return 'SCOPE'
    if 'requested endpoint is not available' in t:
        return 'ENDP'
    if '"code":5006' in t or '"code": 5006' in t:
        return '5006'
    if s == 200:
        return 'OK:' + t[:100].replace('\n', ' ')
    if 'Missing' in t and 'Authorization' in t:
        return 'NOTOKEN'
    if 'maintenance' in hd.get('location', ''):
        return 'MAINT'
    return 'X:' + t[:80].replace('\n', ' ')


def main():
    body = ('grant_type=partner&client_id=%s&client_secret=%s&partner_id=179'
            % (CID, CSEC)).encode()
    s, hd, b = hreq('POST', '/auth/access_token',
                    {'Content-Type': 'application/x-www-form-urlencoded', 'Accept': ACC3}, body)
    tok = ''
    try: tok = json.loads(b).get('access_token', '')
    except Exception: pass
    print('AUTH %d toklen %d' % (s, len(tok)), flush=True)
    AH = {'Authorization': 'Bearer ' + tok, 'Accept': ACC3}
    for lab, m, uri, acc in ITEMS:
        s, hd, b = hreq(m, uri, {'Authorization': 'Bearer ' + tok, 'Accept': acc})
        print('R|%s|%d|%s' % (lab, s, tag(s, hd, b)[:110]), flush=True)

    # python-urllib UA + a couple of repeats (compat check)
    for lab, m, uri in [('py_v3_cred', 'GET', '/v3/retailmeta/suppliers/1/credentials'),
                        ('py_v1_cred', 'GET', '/v1/retailmeta/suppliers/1/credentials')]:
        s, hd, b = hreq(m, uri, {'Authorization': 'Bearer ' + tok, 'Accept': ACC3})
        print('R|%s|%d|%s' % (lab, s, tag(s, hd, b)[:110]), flush=True)

    print('DONE %.1fs' % (time.time() - T0), flush=True)


try:
    main()
except Exception:
    print('EXC', traceback.format_exc()[-500:])