import socket, ssl, time

ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
IP = '18.202.193.221'

def req(ip, port, sni, host, path='/', timeout=6):
    try:
        t0 = time.time()
        s = socket.create_connection((ip, port), timeout=timeout)
        if port == 443:
            s = ctx.wrap_socket(s, server_hostname=sni)
        s.settimeout(timeout)
        r = 'GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: M/5\r\nConnection: close\r\n\r\n' % (path, host)
        s.sendall(r.encode())
        d = b''
        while len(d) < 600:
            try: x = s.recv(2048)
            except Exception: break
            if not x: break
            d += x
        hd, bd = d.split(b'\r\n\r\n', 1) if b'\r\n\r\n' in d else (d, b'')
        return ' '.join(hd.split(b'\r\n')[0].decode('latin1').split()[:2]) + ' | ' + bd[:70].decode('latin1', 'replace').replace('\r\n', ' ')[:70] + ' | %.1fs' % (time.time() - t0)
    except Exception as e:
        return 'ERR ' + type(e).__name__ + ' ' + str(e)[:50]

print('=== HOST VARIANTS (443, IP %s) ===' % IP)
variants = [
    ('emaildigest.production.aws.rewardgateway.net', 'emaildigest.production.aws.rewardgateway.net'),
    ('emaildigest.production.aws.rewardgateway.net', 'rg-emaildigest.production.core.rg-cdn.net'),
    ('rg-emaildigest.production.core.rg-cdn.net', 'rg-emaildigest.production.core.rg-cdn.net'),
    ('rg-emaildigest.production.core.rg-cdn.net', 'emaildigest.production.aws.rewardgateway.net'),
    ('emaildigest.rewardgateway.net', 'emaildigest.rewardgateway.net'),
    ('emaildigest.production.aws.rewardgateway.net', 'emaildigest.rewardgateway.net'),
    ('emaildigest.rewardgateway.net', 'emaildigest.production.aws.rewardgateway.net'),
]
for sni, host in variants:
    print('SNI=%s HOST=%s -> %s' % (sni[:45], host[:45], req(IP, 443, sni, host, '/healthz')))

print('=== PORTS ===')
for p in [80, 443, 8080, 8443, 8000, 3000, 5000, 9000, 81, 4443]:
    try:
        s = socket.create_connection((IP, p), timeout=3); s.close(); print('OPEN', p)
    except Exception as e:
        print('CLOSED', p, type(e).__name__)

print('=== HTTP80 host variants ===')
for h in ['emaildigest.production.aws.rewardgateway.net', 'rg-emaildigest.production.core.rg-cdn.net', 'emaildigest.rewardgateway.net']:
    print(h[:50], '->', req(IP, 80, None, h, '/healthz'))
