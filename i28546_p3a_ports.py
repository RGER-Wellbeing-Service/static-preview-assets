import socket, ssl, time
from concurrent.futures import ThreadPoolExecutor

ZONE = 'production.core.rg-cdn.net'
NAMES = ['checkout', 'rg-consent', 'rg-auth', 'rg-search', 'rg-reporting', 'rgsuperset',
         'rg-metadata', 'rg-emaildigest', 'rg-pma', 'tableau-2024-2-5']
PORTS = [22, 25, 80, 443, 389, 636, 1433, 1521, 2181, 2375, 3000, 3306, 33060, 5000, 5432,
         5672, 6379, 8000, 8080, 8443, 8500, 8888, 9000, 9092, 9200, 10250, 11211, 15672, 27017]

def resolve(name):
    hits = {}
    for h in (name,):
        try:
            for x in socket.getaddrinfo(h, None, socket.AF_INET):
                hits.setdefault(x[4][0], 1)
        except Exception as e:
            pass
    return sorted(hits.keys())

hosts = {}
for n in NAMES:
    fq = n + '.' + ZONE
    ips = resolve(fq)
    hosts[fq] = ips
    print('H', fq, ','.join(ips) if ips else 'NORES')

def port_open(ip, p, t=2.0):
    s = socket.socket()
    s.settimeout(t)
    try:
        r = s.connect_ex((ip, p))
        return r == 0
    except Exception:
        return False
    finally:
        s.close()

openmap = {}
jobs = []
for fq, ips in hosts.items():
    for ip in ips:
        for p in PORTS:
            jobs.append((fq, ip, p))

with ThreadPoolExecutor(max_workers=120) as ex:
    for (fq, ip, p), ok in zip(jobs, ex.map(lambda a: port_open(a[1], a[2]), jobs)):
        if ok:
            openmap.setdefault(ip, []).append(p)

for fq, ips in hosts.items():
    for ip in ips:
        print('OPEN', fq.split('.')[0], ip, openmap.get(ip, []))

def read_banner(ip, p, send=None, t=2.5, mx=600):
    try:
        s = socket.create_connection((ip, p), timeout=2.0)
        s.settimeout(t)
        if send:
            s.sendall(send)
        d = b''
        try:
            while len(d) < mx:
                x = s.recv(1024)
                if not x:
                    break
                d += x
        except Exception:
            pass
        s.close()
        return d[:mx]
    except Exception as e:
        return b'ERR' + str(e)[:60].encode()

def http_probe(ip, port, host, tlsflag=False, t=3.0, mx=1400):
    t0 = time.time()
    try:
        s = socket.create_connection((ip, port), timeout=t)
        s.settimeout(t)
        if tlsflag:
            cs = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            cs.check_hostname = False
            cs.verify_mode = ssl.CERT_NONE
            s = cs.wrap_socket(s, server_hostname=host)
        req = ('GET / HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\nConnection: close\r\n\r\n' % host).encode()
        s.sendall(req)
        d = b''
        while len(d) < mx:
            try:
                x = s.recv(2048)
            except Exception:
                break
            if not x:
                break
            d += x
        s.close()
        head, _, body = d.partition(b'\r\n\r\n')
        hl = head.decode('latin1', 'replace').split('\r\n')
        st = hl[0] if hl else ''
        keep = []
        for h in hl[1:]:
            lo = h.lower()
            if lo.startswith(('server:', 'location:', 'content-type:', 'content-length:', 'x-powered-by:', 'www-authenticate:', 'set-cookie:')):
                keep.append(h[:100])
        bt = body[:220].decode('latin1', 'replace').replace('\r', ' ').replace('\n', ' ')
        return '%s %.1fs | %s | %s | %s' % (st, time.time() - t0, ' ; '.join(keep)[:220], bt)
    except Exception as e:
        return 'ERR %s %s %.1fs' % (type(e).__name__, str(e)[:50], time.time() - t0)

if True:
  pass
for fq, ips in []:
    short = fq.split('.')[0]
    for ip in ips:
        for p in openmap.get(ip, []):
            if p == 22:
                b = read_banner(ip, p)
                print('SSH', short, ip, b[:120].decode('latin1', 'replace').replace('\r', '|').replace('\n', '|'))
            elif p == 3306:
                b = read_banner(ip, p)
                print('MYSQL', short, ip, b[:150].decode('latin1', 'replace').replace('\r', '|').replace('\n', '|'))
            elif p == 6379:
                b = read_banner(ip, p, b'PING\r\n')
                print('REDIS', short, ip, b[:150].decode('latin1', 'replace').replace('\r', '|').replace('\n', '|'))
            elif p == 11211:
                b = read_banner(ip, p, b'version\r\n')
                print('MEMC', short, ip, b[:120].decode('latin1', 'replace').replace('\r', '|').replace('\n', '|'))
            elif p in (80, 8080, 8000, 3000, 5000, 8888, 9000, 9200, 15672, 8500, 2375, 10250):
                print('HTTP', short, ip, p, http_probe(ip, p, fq, False))
            elif p in (443, 8443):
                print('HTTPS', short, ip, p, http_probe(ip, p, fq, True))
            elif p in (25, 5432, 1521, 1433, 5672, 2181, 9092, 27017):
                print('P', p, short, ip, '(open)')
print('DONE')
