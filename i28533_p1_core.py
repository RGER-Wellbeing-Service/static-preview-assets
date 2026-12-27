import socket, ssl, time, threading, subprocess

def sh(c, t=15):
    try:
        return subprocess.run(c, shell=True, capture_output=True, text=True, timeout=t).stdout.strip()
    except Exception as e:
        return 'ERR' + type(e).__name__

print('HOST', socket.gethostname())
print('EGRESS', sh('curl -sS -m 6 https://checkip.amazonaws.com'))
print('PMYSQL', sh("python3 -c 'import pymysql;print(1)' 2>&1|tail -1"), sh('which mysql 2>&1'), sh('which mariadb 2>&1'))

CORE = 'rg-pma.production.core.rg-cdn.net'
try:
    ips = sorted(set(x[4][0] for x in socket.getaddrinfo(CORE, None)))
    print('DNS', CORE, ips)
except Exception as e:
    print('DNSERR', type(e).__name__, str(e)[:60])
try:
    print('DNS-aws', sorted(set(x[4][0] for x in socket.getaddrinfo('rg-pma.production.aws.rewardgateway.net', None))))
except Exception as e:
    print('DNSERR-aws', str(e)[:50])

IPS = ['52.49.32.208', '63.32.253.39', '52.211.245.58']
PORTS = [22, 80, 443, 3306, 33060, 8080, 8443, 8000, 9000, 3000, 8888, 8001]
res = {}

def chk(ip, p):
    s = socket.socket(); s.settimeout(2.0)
    try:
        if s.connect_ex((ip, p)) == 0:
            res.setdefault(ip, []).append(p)
    except Exception:
        pass
    finally:
        s.close()

ths = []
for ip in IPS:
    for p in PORTS:
        t = threading.Thread(target=chk, args=(ip, p)); t.start(); ths.append(t)
for t in ths:
    t.join()
for ip in IPS:
    print('OPEN', ip, sorted(res.get(ip, [])))

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

def get(ip, port, tls, path='/'):
    t0 = time.time()
    try:
        s = socket.create_connection((ip, port), timeout=5)
        if tls:
            s = ctx.wrap_socket(s, server_hostname=CORE)
        s.settimeout(5)
        s.sendall(('GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\nConnection: close\r\n\r\n' % (path, CORE)).encode())
        d = b''
        while True:
            x = s.recv(8192)
            if not x:
                break
            d += x
            if len(d) > 12000:
                break
        head = d.split(b'\r\n\r\n', 1)[0].decode('latin1', 'replace').split('\r\n')
        st = head[0] if head else ''
        hd = ' ; '.join(h for h in head[1:] if h.lower().startswith(('server:', 'location:', 'content-type:', 'content-length:', 'set-cookie:', 'x-powered-by:', 'www-authenticate:', 'x-redirect:')))[:200]
        bd = d.split(b'\r\n\r\n', 1)[1][:160] if b'\r\n\r\n' in d else b''
        print('GET', ip, port, tls, path, '=>', st, '%.1fs' % (time.time() - t0), '|', hd, '|', bd.decode('latin1', 'replace').replace('\r', ' ').replace('\n', ' ')[:160])
    except Exception as e:
        print('GET', ip, port, tls, path, '=> ERR', type(e).__name__, str(e)[:70], '%.1fs' % (time.time() - t0))

for ip in IPS:
    op = res.get(ip, [])
    if 443 in op:
        get(ip, 443, True, '/')
        get(ip, 443, True, '/phpmyadmin/')
    if 80 in op:
        get(ip, 80, False, '/')
        get(ip, 80, False, '/phpmyadmin/')
    for p in (8080, 8443, 8000, 9000):
        if p in op:
            get(ip, p, p == 8443, '/')
    if 3306 in op:
        try:
            s = socket.create_connection((ip, 3306), timeout=4); s.settimeout(4)
            b = s.recv(256)
            print('MYSQL', ip, b[:120])
            s.close()
        except Exception as e:
            print('MYSQLERR', ip, type(e).__name__, str(e)[:60])
    if 22 in op:
        try:
            s = socket.create_connection((ip, 22), timeout=4); s.settimeout(4)
            print('SSH', ip, s.recv(200).strip()[:120]); s.close()
        except Exception as e:
            print('SSHERR', ip, type(e).__name__, str(e)[:60])
print('DONE')
