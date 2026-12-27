import socket, ssl, time

CORE = 'rg-pma.production.core.rg-cdn.net'
AW = 'rg-pma.production.aws.rewardgateway.net'
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

def fetch(ip, port, path, hosthdr, sni=None, timeout=8, maxread=20000):
    t0 = time.time()
    try:
        s = socket.create_connection((ip, port), timeout=timeout)
        if port == 443:
            s = ctx.wrap_socket(s, server_hostname=sni or hosthdr)
        s.settimeout(timeout)
        s.sendall(('GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\nConnection: close\r\n\r\n' % (path, hosthdr)).encode())
        d = b''
        while True:
            x = s.recv(65536)
            if not x: break
            d += x
            if len(d) > maxread: break
        return d[:300].decode('latin1').replace('\r', '|').replace('\n', '|')[:300]
    except Exception as e:
        return 'ERR %s %s' % (type(e).__name__, str(e)[:70])

ips = ['52.49.32.208', '63.32.253.39', '52.211.245.58']
for ip in ips:
    op = []
    for p in [22, 80, 443, 3306, 8080, 8443, 8000, 9000, 33060]:
        s = socket.socket(); s.settimeout(2)
        try:
            if s.connect_ex((ip, p)) == 0: op.append(p)
        except Exception: pass
        finally: s.close()
    print('CORE', ip, 'OPEN', op)
    if 443 in op:
        print(' 443core / ->', fetch(ip, 443, '/', CORE, CORE))
        print(' 443aw / ->', fetch(ip, 443, '/', AW, AW))
        print(' 443core /phpmyadmin ->', fetch(ip, 443, '/phpmyadmin/', CORE, CORE))
        print(' 443core /phpmyadmin/index.php ->', fetch(ip, 443, '/phpmyadmin/index.php', CORE, CORE))
    if 80 in op:
        print(' 80core / ->', fetch(ip, 80, '/', CORE))
    if 3306 in op:
        try:
            s = socket.create_connection((ip, 3306), timeout=5); s.settimeout(5)
            b = s.recv(200)
            print(' 3306 banner ->', repr(b[:120]))
            s.close()
        except Exception as e:
            print(' 3306 ERR', type(e).__name__, str(e)[:60])

# config.inc.php 403 detail on aw host
print('AW cfg403 ->', fetch(AW, 443, '/phpmyadmin/config.inc.php', AW))
print('AW cfg2 ->', fetch(AW, 443, '/config.inc.php', AW, AW))
print('AW git ->', fetch(AW, 443, '/.git/config', AW, AW))
