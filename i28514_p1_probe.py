import socket, ssl, time, subprocess, sys

def sh(c, t=20):
    try:
        return subprocess.run(c, shell=True, capture_output=True, text=True, timeout=t).stdout.strip()
    except Exception as e:
        return 'ERR ' + repr(e)[:50]

print('HOST', socket.gethostname())
print('EGRESS', sh('curl -sS -m 8 https://checkip.amazonaws.com'))
names = ['rg-pma.production.aws.rewardgateway.net', 'pma.rewardgateway.co.uk',
         'rg-pma.production.core.rg-cdn.net', 'rg-pma.core.rg-cdn.net',
         'rg-pma.internal', 'rg-pma', 'pma']
for n in names:
    try:
        ips = sorted(set(x[4][0] for x in socket.getaddrinfo(n, None)))
        print('DNS', n, ips)
    except Exception as e:
        print('DNSERR', n, type(e).__name__, str(e)[:40])
print('HOSTS', open('/etc/hosts').read().replace('\n', '|')[:160])

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

def req(host, port, path, hosthdr, sni=None, timeout=8, once=True):
    t0 = time.time()
    try:
        s = socket.create_connection((host, port), timeout=timeout)
        if port == 443:
            s = ctx.wrap_socket(s, server_hostname=sni or hosthdr)
        s.settimeout(timeout)
        s.sendall(('GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\nConnection: close\r\n\r\n' % (path, hosthdr)).encode())
        d = b''
        while True:
            x = s.recv(4096)
            if not x:
                break
            d += x
            if len(d) > 4000:
                break
        head = d.split(b'\r\n\r\n', 1)[0].decode('latin1').split('\r\n')
        st = head[0] if head else ''
        hd = ' ; '.join(h for h in head[1:] if h.lower().startswith(('server:', 'location:', 'content-type:', 'content-length:', 'set-cookie:', 'x-powered-by:')) or h.lower().startswith('www-authenticate'))[:220]
        bd = d.split(b'\r\n\r\n', 1)[1][:120] if b'\r\n\r\n' in d else b''
        print('R', host, port, path, hosthdr, '=>', st, '%.1fs' % (time.time() - t0), '|', hd, '|', bd.decode('latin1').replace('\r', ' ').replace('\n', ' ')[:120])
    except Exception as e:
        print('R', host, port, path, hosthdr, '=> ERR', type(e).__name__, str(e)[:60], '%.1fs' % (time.time() - t0))

H = 'rg-pma.production.aws.rewardgateway.net'
req(H, 443, '/', H)
req(H, 443, '/phpmyadmin/', H)
req(H, 443, '/phpMyAdmin/', H)
req(H, 443, '/pma/', H)
req(H, 443, '/index.php', H)
req(H, 80, '/', H)
req('13.248.156.111', 443, '/', H, sni=H)
req('76.223.26.67', 443, '/', H, sni=H)
req(H, 443, '/', 'pma.rewardgateway.co.uk')
req(H, 443, '/', 'pma.rewardgateway.net')

# quick port check on GA ip + hostname
for tgt in ['13.248.156.111', H]:
    op = []
    for p in [80, 443, 3306, 8080, 8443, 8000, 9000, 22]:
        s = socket.socket(); s.settimeout(2)
        try:
            if s.connect_ex((tgt, p)) == 0:
                op.append(p)
        except Exception:
            pass
        finally:
            s.close()
    print('PORTS', tgt, op)
