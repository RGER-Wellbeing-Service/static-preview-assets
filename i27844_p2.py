import socket, ssl, time

UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'

def rawtls(ip, port, sni, host, path='/', httpver='HTTP/1.1', extra='', timeout=8):
    t0 = time.time()
    try:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        s = socket.create_connection((ip, port), timeout=timeout)
        ss = ctx.wrap_socket(s, server_hostname=sni)
        req = 'GET %s %s\r\n' % (path, httpver)
        if host is not None:
            req += 'Host: %s\r\n' % host
        req += 'User-Agent: %s\r\nAccept: application/vnd.rewardgateway+json; version=3.0\r\nAccept-Encoding: identity\r\n' % UA
        req += extra
        req += 'Connection: close\r\n\r\n'
        ss.sendall(req.encode())
        data = b''
        while len(data) < 1500:
            try:
                chunk = ss.recv(1500)
            except Exception:
                break
            if not chunk:
                break
            data += chunk
        ss.close()
        head = data.split(b'\r\n\r\n', 1)
        first = data.split(b'\r\n', 1)[0]
        return '%s:%d sni=%s host=%s -> %s | %r | t=%.1f' % (ip, port, sni, host, first.decode('latin1')[:80], head[-1][:120], time.time()-t0)
    except Exception as e:
        return '%s:%d sni=%s host=%s -> ERR %r t=%.1f' % (ip, port, sni, host, e, time.time()-t0)

STG_IP = '52.223.15.82'
PRD_IP = '3.33.252.102'
S = 'api.testing.aws.rewardgateway.net'
M = 'manage.testing.aws.rewardgateway.net'
P = 'api.rewardgateway.net'

print('== host-swap tests ==', flush=True)
print('A', rawtls(PRD_IP, 443, P, S, '/healthz'), flush=True)
print('B', rawtls(PRD_IP, 443, P, M, '/'), flush=True)
print('C', rawtls(STG_IP, 443, S, P, '/healthz'), flush=True)
print('D', rawtls(STG_IP, 443, S, S + '.', '/healthz'), flush=True)
print('E', rawtls(STG_IP, 443, S + '.', S, '/healthz'), flush=True)
print('F', rawtls(STG_IP, 443, S, None, '/healthz', 'HTTP/1.0'), flush=True)
print('G', rawtls(STG_IP, 443, S, S, '/healthz', extra='X-Forwarded-For: 127.0.0.1\r\n'), flush=True)
print('H', rawtls(STG_IP, 443, S, S + ':443', '/healthz'), flush=True)

print('== alt ports on staging GA ==', flush=True)
for port in (80, 8080, 8443):
    try:
        s = socket.create_connection((STG_IP, port), timeout=5)
        try:
            ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
            ss = ctx.wrap_socket(s, server_hostname=S)
            ss.sendall(('GET /healthz HTTP/1.1\r\nHost: %s\r\nConnection: close\r\n\r\n' % S).encode())
            d = ss.recv(400)
            print('PORT', port, 'TLS', repr(d[:200]), flush=True)
            ss.close()
        except Exception as e:
            print('PORT', port, 'TCPopen TLSERR', repr(e)[:100], flush=True)
            try:
                s.sendall(('GET /healthz HTTP/1.1\r\nHost: %s\r\nConnection: close\r\n\r\n' % S).encode())
                print('PORT', port, 'plain', repr(s.recv(400)[:200]), flush=True)
            except Exception as e2:
                print('PORT', port, 'plain ERR', repr(e2)[:80], flush=True)
            s.close()
    except Exception as e:
        print('PORT', port, 'ERR', repr(e)[:100], flush=True)
print('END', flush=True)
