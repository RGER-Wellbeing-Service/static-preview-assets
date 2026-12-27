import socket, ssl, time, json
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

def cert_info(host, port=443, sni=None, timeout=10):
    try:
        s = socket.create_connection((host, port), timeout=timeout)
        s = ctx.wrap_socket(s, server_hostname=(sni or host))
        c = s.getpeercert()
        s.close()
        return {'subj': c.get('subject'), 'san': c.get('subjectAltName'), 'issuer': c.get('issuer'), 'nb': c.get('notBefore'), 'na': c.get('notAfter')}
    except Exception as e:
        return {'exc': repr(e)[:120]}

def req(host, path='/', port=443, hdrs=None, sni=None, timeout=10):
    try:
        s = socket.create_connection((host, port), timeout=timeout)
        if port == 443:
            s = ctx.wrap_socket(s, server_hostname=(sni or host))
        h = {'Host': host, 'User-Agent': 'python-requests/2.31.0', 'Connection': 'close'}
        if hdrs: h.update(hdrs)
        s.sendall(('GET ' + path + ' HTTP/1.1\r\n' + ''.join('%s: %s\r\n' % (k, v) for k, v in h.items()) + '\r\n').encode())
        buf = b''
        while len(buf) < 2000:
            d = s.recv(4096)
            if not d: break
            buf += d
            if b'\r\n\r\n' in buf: break
        s.close()
        head, _, body = buf.partition(b'\r\n\r\n')
        ls = head.decode('latin1').split('\r\n')
        d = dict(l.split(':', 1) for l in ls[1:] if ':' in l)
        d = {k.strip().lower(): v.strip() for k, v in d.items()}
        return '%s | srv=%s loc=%s ct=%s n=%s body=%s' % (ls[0].split(' ', 1)[1] if ' ' in ls[0] else ls[0], d.get('server', ''), d.get('location', ''), d.get('content-type', ''), d.get('content-length', ''), body[:90].decode('utf8', 'replace').replace('\n', ' '))
    except Exception as e:
        return 'EXC ' + repr(e)[:110]

for h in ['api.testing.aws.rewardgateway.net', 'identity.testing.aws.rewardgateway.net']:
    print('CERT', h, json.dumps(cert_info(h), ensure_ascii=False)[:500])
    print('PORT80', h, req(h, '/', 80))
    print('METHODS', h, req(h, '/', 443, {'X-HTTP-Method-Override': 'GET'})[:150])

print('### other testing hosts')
for h in ['static.testing.aws.rewardgateway.net', 'ugc.testing.aws.rewardgateway.net', 'wellbeing-storage-staging.testing.aws.rewardgateway.net', 'www.testing.aws.rewardgateway.net']:
    try:
        ips = sorted(set(x[4][0] for x in socket.getaddrinfo(h, 443, proto=socket.IPPROTO_TCP)))
    except Exception as e:
        ips = 'ERR ' + repr(e)[:60]
    print('DNS', h, ips)
    print('GET', h, req(h, '/')[:220], '| cert', json.dumps(cert_info(h), ensure_ascii=False)[:180])
