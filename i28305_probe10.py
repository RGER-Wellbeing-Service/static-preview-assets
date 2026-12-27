import socket, ssl
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

def raw(host, path='/', headers=None, sni=None, port=443, timeout=10):
    try:
        s = socket.create_connection((host, port), timeout=timeout)
        if port == 443: s = ctx.wrap_socket(s, server_hostname=(sni or host))
        h = {'Host': sni or host, 'User-Agent': 'python-requests/2.31.0', 'Connection': 'close'}
        if headers: h.update(headers)
        s.sendall(('GET ' + path + ' HTTP/1.1\r\n' + ''.join('%s: %s\r\n' % (k, v) for k, v in h.items()) + '\r\n').encode())
        buf = b''
        while len(buf) < 4000:
            d = s.recv(4096)
            if not d: break
            buf += d
        s.close()
        head, _, body = buf.partition(b'\r\n\r\n')
        ls = head.decode('latin1').split('\r\n')
        return ls[0], {l.split(':',1)[0].strip().lower(): l.split(':',1)[1].strip() for l in ls[1:] if ':' in l}, body
    except Exception as e:
        return 'EXC ' + repr(e)[:80], {}, b''

st, hd, bd = raw('api.testing.aws.rewardgateway.com', '/healthz')
print('HEALTHZ', st, hd, repr(bd[:200]))
st, hd, bd = raw('api.testing.aws.rewardgateway.com', '/.well-known/openid-configuration')
print('OIDC', st, hd)
print('OIDCBODY', bd[:500].decode('utf8', 'replace').replace('\n', ' '))

print('### host variations on api.testing GA')
for host in ['api.rewardgateway.com', 'www.rewardgateway.com', 'rewardgateway.com', 'api.testing.aws.rewardgateway.co.uk', 'api.rewardgateway.co.uk']:
    st, hd, bd = raw('13.248.156.111', '/', {'Host': host}, sni=host)
    print(host, '->', st, hd.get('server'), hd.get('content-type'), len(bd), bd[:60].decode('utf8','replace').replace('\n',' '))
