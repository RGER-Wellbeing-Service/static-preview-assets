import socket, ssl, concurrent.futures as cf

ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
H = 'emaildigest.production.aws.rewardgateway.net'

def raw(method, path, hdrs=None, body=b'', timeout=5, maxb=1200):
    try:
        s = socket.create_connection((H, 443), timeout=timeout)
        s = ctx.wrap_socket(s, server_hostname=H)
        s.settimeout(timeout)
        h = {'Host': H, 'User-Agent': 'Mozilla/5.0', 'Accept': '*/*', 'Connection': 'close'}
        if hdrs: h.update(hdrs)
        if body: h['Content-Length'] = str(len(body))
        req = method + ' ' + path + ' HTTP/1.1\r\n' + ''.join('%s: %s\r\n' % (k, v) for k, v in h.items()) + '\r\n'
        s.sendall(req.encode() + body)
        data = b''
        while len(data) < maxb:
            try: d = s.recv(4096)
            except Exception: break
            if not d: break
            data += d
        return data
    except Exception as e:
        return ('ERR ' + type(e).__name__ + ' ' + str(e)[:40]).encode()

st, hd, bd = None, b'', b''
r = raw('GET', '/healthz')
hd, bd = r.split(b'\r\n\r\n', 1) if b'\r\n\r\n' in r else (r, b'')
print('HEALTHZ ALL HEADERS:'); print(hd.decode('latin1')[:500]); print('BODY', repr(bd[:60]))

base = raw('GET', '/zzz-nonexistent-abc')
BASE_BODY = base.split(b'\r\n\r\n', 1)[1] if b'\r\n\r\n' in base else b''
print('BASE404', repr(base[:160]))

cands = set()
pres = ['', '/emaildigest', '/email-digest', '/api', '/v1', '/v2', '/v3', '/api/v1', '/api/v2', '/api/v3',
        '/api/emaildigest', '/api/v1/emaildigest', '/api/v2/emaildigest', '/api/v3/emaildigest',
        '/internal', '/internal/v1', '/admin', '/v3.0', '/emaildigest/v1']
sufs = ['', '/content', '/emaildigest', '/digest', '/config', '/settings', '/preview', '/send', '/templates',
        '/template', '/health', '/status', '/version', '/subscriptions', '/preferences', '/token', '/render',
        '/test', '/scheme', '/schemes', '/batch', '/jobs', '/metrics', '/ping', '/email-digest', '/emaildigest/content',
        '/content/emaildigest', '/extra-toggle', '/toggles', '/period', '/periods', '/notifications']
for p in pres:
    for s in sufs:
        cands.add(p + s)
cands.update(['/scheme/8bc011d8-ee32-4270-a26f-b7fb417968f1/impersonate-token',
              '/schemes/8bc011d8-ee32-4270-a26f-b7fb417968f1/impersonate-token',
              '/impersonate-token', '/healthz/ready', '/healthz/live', '/debug/pprof/',
              '/api/healthz', '/content', '/emaildigest', '/emaildigest.content'])
cands.discard('/healthz')

def job(p):
    for m in ('GET', 'POST'):
        r = raw(m, p)
        if b'\r\n\r\n' not in r: continue
        hd, bd = r.split(b'\r\n\r\n', 1)
        if bd == BASE_BODY and b'404 Not Found' in hd.split(b'\r\n')[0]: continue
        return (m, p, hd.split(b'\r\n')[0].decode('latin1'), hd.decode('latin1')[:200], bd[:120])
    return None

hits = []
with cf.ThreadPoolExecutor(16) as ex:
    for res in ex.map(job, sorted(cands)):
        if res: hits.append(res)
print('CANDS', len(cands), 'HITS', len(hits))
for m, p, stt, hh, bb in hits[:60]:
    print('*', m, p, '->', stt[:45], repr(bb[:100]))
    for ln in hh.split('\r\n')[1:]:
        if ln.lower().startswith(('content-type', 'allow', 'www-authenticate', 'location', 'x-')): print('   ', ln[:100])
