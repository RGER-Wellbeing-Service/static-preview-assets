import socket

IP0 = '52.49.32.208'

def mgr(what, timeout=15, maxread=400000):
    try:
        s = socket.create_connection((IP0, 80), timeout=4)
        s.settimeout(timeout)
        s.sendall(('GET cache_object://localhost/%s HTTP/1.1\r\nHost: localhost\r\nUser-Agent: Mozilla/5.0\r\nConnection: close\r\n\r\n' % what).encode())
        d = b''
        while True:
            x = s.recv(65536)
            if not x: break
            d += x
            if len(d) > maxread: break
        s.close()
        body = d.split(b'\r\n\r\n', 1)[1] if b'\r\n\r\n' in d else d
        return body
    except Exception as e:
        return ('ERR %s %s' % (type(e).__name__, str(e)[:60])).encode()

for p in ['active_requests', 'client_list', 'external_acl', 'server_list', 'http_headers']:
    b = mgr(p)
    open('/tmp/m_%s.txt' % p, 'wb').write(b)
    print('===', p, len(b))
    print(b[:700].decode('utf8', 'replace').replace('\r', ''))
print('DONE')
