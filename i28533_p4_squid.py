import socket, time
from concurrent.futures import ThreadPoolExecutor

IPS = ['52.49.32.208', '63.32.253.39', '52.211.245.58']
IP0 = IPS[0]

def raw(ip, port, data, timeout=6, maxread=1200):
    t0 = time.time()
    try:
        s = socket.create_connection((ip, port), timeout=4)
        s.settimeout(timeout)
        s.sendall(data)
        d = b''
        while True:
            try:
                x = s.recv(4096)
            except socket.timeout:
                d += b'<TIMEOUT>'
                break
            if not x:
                break
            d += x
            if len(d) > maxread: break
        s.close()
        return d[:200].decode('latin1', 'replace').replace('\r', '|').replace('\n', '|') + ' %.1fs' % (time.time() - t0)
    except Exception as e:
        return 'ERR %s %s %.1fs' % (type(e).__name__, str(e)[:50], time.time() - t0)

def req1(ip, port, path, host='example.com', extra=''):
    return ('GET http://%s%s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\n%sConnection: close\r\n\r\n' % (host, path, host, extra)).encode()

def conn1(ip, port, tgt):
    return ('CONNECT %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\n\r\n' % (tgt, tgt)).encode()

jobs = []
def add(name, ip, port, data, to=6):
    jobs.append((name, ip, port, data, to))

# 1. squid forward proxy test on port 80
add('P80->example.com', IP0, 80, req1(IP0, 80, '/', 'example.com'))
add('P80->example.com:80', IP0, 80, req1(IP0, 80, '/', 'example.com:80'))
add('P80-CONNECT-example443', IP0, 80, conn1(IP0, 80, 'example.com:443'))
# 2. internal targets via squid
add('P80->IMDS', IP0, 80, req1(IP0, 80, '/latest/meta-data/', '169.254.169.254'))
add('P80->127.0.0.1', IP0, 80, req1(IP0, 80, '/', '127.0.0.1:80'))
add('P80->localhost8080', IP0, 80, req1(IP0, 80, '/', 'localhost:8080'))
add('P80-CONNECT-127.0.0.1-3306', IP0, 80, conn1(IP0, 80, '127.0.0.1:3306'))
add('P80-CONNECT-localhost-3306', IP0, 80, conn1(IP0, 80, 'localhost:3306'))
add('P80->mgr', IP0, 80, req1(IP0, 80, '/squid-internal-mgr/info', 'localhost'))
add('P80->mgr2', IP0, 80, req1(IP0, 80, '/squid-internal-mgr/menu', 'localhost'))
# 3. other ports with absolute URI
for ip in IPS:
    add('P8443->example' + ip[-3:], ip, 8443, req1(ip, 8443, '/', 'example.com'))
    add('P443->example' + ip[-3:], ip, 443, req1(ip, 443, '/', 'example.com'))
# 4. squid version via 400 error page
add('P80-badreq', IP0, 80, b'GET / HTTP/1.1\r\nHost:\r\n\r\n')
# 5. other IPs squid check
for ip in IPS[1:]:
    add('P80-example-' + ip[-3:], ip, 80, req1(ip, 80, '/', 'example.com'))

out = [None] * len(jobs)
with ThreadPoolExecutor(max_workers=16) as ex:
    futs = {ex.submit(raw, ip, port, data, to): i for i, (name, ip, port, data, to) in enumerate(jobs)}
    for fu, i in futs.items():
        try:
            out[i] = fu.result(timeout=30)
        except Exception as e:
            out[i] = 'JOBERR %s' % type(e).__name__
for (name, *_rest), line in zip(jobs, out):
    print(name, '=>', line)
print('DONE')
