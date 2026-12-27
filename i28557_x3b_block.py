import socket, ssl, time

IP = '52.48.213.89'
RX = 'xexec-redirects.production.core.rg-cdn.net'

def req(ip, host, path='/', method='GET', t=6.0, mx=2000, hdrs=None):
    t0 = time.time()
    try:
        s = socket.create_connection((ip, 443), timeout=t); s.settimeout(t)
        cs = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); cs.check_hostname = False; cs.verify_mode = ssl.CERT_NONE
        s = cs.wrap_socket(s, server_hostname=host)
        hs = 'Host: %s\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\n' % host
        if hdrs: hs += hdrs
        s.sendall(('%s %s HTTP/1.1\r\n%sConnection: close\r\n\r\n' % (method, path, hs)).encode())
        d = b''
        while len(d) < mx:
            try: x = s.recv(4096)
            except Exception: break
            if not x: break
            d += x
        s.close()
        head, _, body = d.partition(b'\r\n\r\n')
        lines = head.decode('latin1', 'replace').split('\r\n')
        st = (lines[0] if lines else 'EMPTY')
        h = {}
        for l in lines[1:]:
            if ':' in l:
                k, v = l.split(':', 1); h[k.strip().lower()] = v.strip()
        return st, h, body, time.time() - t0
    except Exception as e:
        return 'ERR %s' % type(e).__name__, {}, b'', time.time() - t0

print('== BLOCK map rx')
for q in ['/?x=127.0.0.1', '/?url=http%3A%2F%2F127.0.0.1%2F', '/127.0.0.1', '/?url=localhost',
          '/?url=10.0.0.1', '/?url=192.168.1.1', '/?url=0.0.0.0', '/?url=[::1]', '/?url=169.254.169.254',
          '/?url=metadata.google.internal', '/?url=foo.bar', '/?redirect=http://127.0.0.1/',
          '/?foo=http://127.0.0.1/', '/?url=127.0.0.1:80', '/?url=%31%32%37.0.0.1']:
    st, h, body, dt = req(IP, RX, q)
    print('B', q[:44], '=>', st[:20], 'len=%d' % len(body), '%.0fms' % (dt * 1000))

print('== BLOCK on xexec.com host')
for q in ['/127.0.0.1', '/?url=http://127.0.0.1/', '/?url=http://169.254.169.254/', '/?x=127.0.0.1']:
    st, h, body, dt = req(IP, 'xexec.com', q)
    print('BX', q, '=>', st[:24], 'loc=' + h.get('location', '')[:70], 'len=%d' % len(body))

print('== TIMING url fetch rx')
for q in ['/?url=https://example.com', '/?url=http://example.com', '/?url=http://nonexist-9x7q2z.example.com',
          '/?url=file:///etc/passwd', '/?url=gopher://127.0.0.1:25/']:
    st, h, body, dt = req(IP, RX, q)
    print('T', q[:50], '=>', st[:20], '%.0fms' % (dt * 1000), 'len=%d' % len(body))

print('== HOST case/dot')
for hh in ['XEXEC.COM', 'xexec.com.', 'www.xexec.com.', 'xexec.com:443', 'www.xexec.com:443']:
    st, h, body, dt = req(IP, hh, '/')
    print('HC', hh, '=>', st[:26], 'loc=' + h.get('location', '')[:70])

print('DONE')
