import socket, ssl, time, json
import urllib.request, urllib.error, http.client

ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

def raw_req(host, path='/', port=443, headers=None, sni=None, timeout=12, method='GET'):
    t0 = time.time()
    try:
        s = socket.create_connection((host, port), timeout=timeout)
        if port == 443:
            s = ctx.wrap_socket(s, server_hostname=(sni or host))
        h = {'Host': host, 'User-Agent': 'python-requests/2.31.0', 'Connection': 'close'}
        if headers: h.update(headers)
        req = method + ' ' + path + ' HTTP/1.1\r\n' + ''.join('%s: %s\r\n' % (k, v) for k, v in h.items()) + '\r\n'
        s.sendall(req.encode())
        buf = b''
        while len(buf) < 3000:
            try:
                d = s.recv(4096)
            except Exception:
                break
            if not d: break
            buf += d
            if b'\r\n\r\n' in buf: break
        s.close()
        head, _, body = buf.partition(b'\r\n\r\n')
        lines = head.decode('latin1').split('\r\n')
        hdrs = {}
        for l in lines[1:]:
            if ':' in l:
                k, v = l.split(':', 1); hdrs[k.strip().lower()] = v.strip()
        return {'st': lines[0].split(' ', 1)[1] if ' ' in lines[0] else lines[0],
                'len': hdrs.get('content-length', ''), 'srv': hdrs.get('server', ''),
                'waf': hdrs.get('x-amzn-waf-action', ''),
                'all': hdrs, 'body': body[:100].decode('utf8', 'replace').replace('\n', ' '),
                'd': round(time.time()-t0, 2)}
    except Exception as e:
        return {'exc': repr(e)[:120], 'd': round(time.time()-t0, 2)}

print('### api.testing hdr ->')
print(json.dumps(raw_req('api.testing.aws.rewardgateway.net'), ensure_ascii=False))
print('### identity.testing hdr ->')
print(json.dumps(raw_req('identity.testing.aws.rewardgateway.net'), ensure_ascii=False))

print('### variants')
IP = '3.33.145.221'
SNI = 'api.testing.aws.rewardgateway.net'
tests = [
    ('host=api.testing', {'Host': SNI}, '/'),
    ('host=api.rewardgateway.net', {'Host': 'api.rewardgateway.net'}, '/'),
    ('host=testing.aws', {'Host': 'testing.aws.rewardgateway.net'}, '/'),
    ('xff=127.0.0.1', {'Host': SNI, 'X-Forwarded-For': '127.0.0.1'}, '/'),
    ('xff=10.0.0.1', {'Host': SNI, 'X-Forwarded-For': '10.0.0.1'}, '/'),
    ('xfh-forwarded', {'Host': SNI, 'X-Forwarded-Host': SNI, 'X-Forwarded-Proto': 'https'}, '/'),
    ('path=/auth/access_token', {'Host': SNI}, '/auth/access_token'),
]
for name, h, p in tests:
    r = raw_req(IP, p, 443, h, sni=SNI)
    print(name, '::', ('%s srv=%s waf=%s len=%s d=%s %s' % (r.get('st'), r.get('srv'), r.get('waf'), r.get('len'), r.get('d'), (r.get('body') or r.get('exc'))[:70].replace('\n',' '))) if 'exc' not in r else ('EXC '+r['exc']))
