import socket, ssl, subprocess, time

ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
H = 'emaildigest.production.aws.rewardgateway.net'
L = 'emaildigest.rewardgateway.net'

def raw(host, method, path, hdrs=None, body=b'', port=443, timeout=6, maxb=1800):
    try:
        s = socket.create_connection((host, port), timeout=timeout)
        s = ctx.wrap_socket(s, server_hostname=host)
        s.settimeout(timeout)
        h = {'Host': host, 'User-Agent': 'Mozilla/5.0', 'Accept': '*/*', 'Connection': 'close'}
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
        if b'\r\n\r\n' in data: hd, bd = data.split(b'\r\n\r\n', 1)
        else: hd, bd = data, b''
        return hd.split(b'\r\n')[0].decode('latin1'), hd.decode('latin1', 'replace'), bd
    except Exception as e:
        return 'ERR ' + type(e).__name__ + ' ' + str(e)[:40], '', b''

print('=== CERT ===')
print(subprocess.run("(echo | timeout 8 openssl s_client -connect %s:443 -servername %s 2>/dev/null | openssl x509 -noout -subject -ext subjectAltName) 2>&1 | head -c 600" % (H, H), shell=True, capture_output=True, text=True).stdout.strip())

print('=== LEGACY CORS ===')
st, hd, bd = raw(L, 'OPTIONS', '/emaildigest', {'Origin': 'https://manage.rewardgateway.com', 'Access-Control-Request-Method': 'GET', 'Access-Control-Request-Headers': 'impersonate-token,authorization'})
print(st)
for ln in hd.split('\r\n'):
    if ln.lower().startswith(('access-', 'http/', 'allow', 'content-type')): print(' ', ln[:160])
print('BODY', repr(bd[:200]))

print('=== PROD FUZZ ===')
paths = []
for pre in ['', '/api', '/api/v1', '/api/v2', '/api/v3', '/v1', '/v2', '/v3']:
    for suf in ['/emaildigest', '/email-digest', '/digest', '/content', '/emaildigest/content', '/emaildigest/settings',
                '/emaildigest/preview', '/emaildigest/token', '/emaildigest/health', '/emaildigest/status',
                '/emaildigest/template', '/emaildigest/templates', '/impersonate-token', '/scheme', '/schemes',
                '/health', '/status', '/ready', '/version', '/metrics', '/config', '/settings', '/users', '/members']:
        paths.append(pre + suf)
paths += ['/_ignition/health-check', '/_debugbar/open', '/telescope', '/actuator/health', '/actuator', '/actuator/env',
          '/index.php', '/server-status', '/nginx_status', '/api', '/api/', '/graphql', '/robots.txt',
          '/.well-known', '/openapi', '/docs', '/swagger', '/swagger/index.html', '/api-docs']
seen = set()
for p in paths:
    if p in seen: continue
    seen.add(p)
    st, hd, bd = raw(H, 'GET', p)
    code = st.split(' ')[1] if len(st.split(' ')) > 1 else st
    if code == '404' and b'<center>nginx</center>' in bd: continue
    ct = [x for x in hd.split('\r\n') if x.lower().startswith(('content-type', 'allow', 'www-authenticate', 'location'))]
    print('*', p, '->', st[:45], 'len=%d' % len(bd), ';'.join(ct)[:110], repr(bd[:120]))
