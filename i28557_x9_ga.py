import socket, ssl

GA = ['13.248.156.111', '76.223.26.67']
HOSTS = ['xexec-redirects.production.aws.rewardgateway.net',
         'rg-xexec-redirects.production.aws.rewardgateway.net',
         'www.rg-xexec-redirects.production.aws.rewardgateway.net']

def req(ip, host, path='/', t=5.0, mx=1200):
    try:
        s = socket.create_connection((ip, 443), timeout=t); s.settimeout(t)
        cs = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); cs.check_hostname = False; cs.verify_mode = ssl.CERT_NONE
        s = cs.wrap_socket(s, server_hostname=host)
        der = s.getpeercert(binary_form=True)
        cn = ''
        try:
            pem = ssl.DER_cert_to_PEM_cert(der); fn = '/tmp/ga_%s.pem' % host.split('.')[0]
            open(fn, 'w').write(pem); c = ssl._ssl._test_decode_cert(fn)
            for r in c.get('subject', ()):
                for k, v in r:
                    if k == 'commonName': cn = v
        except Exception: pass
        s.sendall(('GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nConnection: close\r\n\r\n' % (path, host)).encode())
        d = b''
        while len(d) < mx:
            try: x = s.recv(2048)
            except Exception: break
            if not x: break
            d += x
        s.close()
        head, _, body = d.partition(b'\r\n\r\n')
        ls = head.decode('latin1', 'replace').split('\r\n')
        loc = ''
        for l in ls[1:]:
            if l.lower().startswith('location:'): loc = l.split(':', 1)[1].strip()
        return '%s srv=%s cn=%s loc=%s len=%d body=%s' % ((ls[0] if ls else 'EMPTY')[:32], (ls[1] if len(ls) > 1 else '')[:30], cn[:30], loc[:60], len(body), body[:60].decode('utf8', 'replace').replace('\n', ' ').replace('\r', ' '))
    except Exception as e:
        return 'ERR %s %s' % (type(e).__name__, str(e)[:45])

for h in HOSTS:
    for ip in GA:
        print('G', ip, h[:40], '=>', req(ip, h)[:200])
print('DONE')
