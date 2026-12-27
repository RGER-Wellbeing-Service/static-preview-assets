import socket, time
from concurrent.futures import ThreadPoolExecutor

IPS = ['52.49.32.208', '63.32.253.39', '52.211.245.58']
IP0 = IPS[0]

def raw(ip, port, data, timeout=6, maxread=1500):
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
        return d[:180].decode('latin1', 'replace').replace('\r', '|').replace('\n', '|') + ' %.1fs' % (time.time() - t0)
    except Exception as e:
        return 'ERR %s %s %.1fs' % (type(e).__name__, str(e)[:50], time.time() - t0)

def g(url, host, extra=''):
    return ('GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\n%sConnection: close\r\n\r\n' % (url, host, extra)).encode()

def c(tgt, host):
    return ('CONNECT %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nProxy-Connection: keep-alive\r\n\r\n' % (tgt, host)).encode()

jobs = []
def add(name, data, to=8, ip=IP0, port=80):
    jobs.append((name, ip, port, data, to))

add('CONNECT-ex-HostEx', c('example.com:443', 'example.com'), 10)
add('CONNECT-127-3306-H127', c('127.0.0.1:3306', '127.0.0.1'), 10)
add('CONNECT-127-80-H127', c('127.0.0.1:80', '127.0.0.1'), 10)
add('CONNECT-self3306-Hself', c('52.49.32.208:3306', '52.49.32.208'), 10)
add('CONNECT-self443', c('52.49.32.208:443', '52.49.32.208'), 10)
add('CONNECT-svs443', c('webservices.storedvalue.com:443', 'webservices.storedvalue.com'), 25)
add('GET-ex-25s', g('http://example.com/', 'example.com'), 25)
add('GET-IMDS-25s', g('http://169.254.169.254/latest/meta-data/', '169.254.169.254'), 25)
add('GET-127-25s', g('http://127.0.0.1/', '127.0.0.1'), 25)
add('GET-mgr', g('http://localhost/squid-internal-mgr/info', 'localhost'), 25)
add('mgr-cacheobj', b'GET cache_object://localhost/info HTTP/1.1\r\nHost: localhost\r\n\r\n', 25)
add('ORIGIN-slash-noHost', b'GET / HTTP/1.1\r\nHost:\r\n\r\n', 8)
add('ORIGIN-slash-localhost', b'GET / HTTP/1.1\r\nHost: localhost\r\n\r\n', 8)
add('ORIGIN-slash-core', b'GET / HTTP/1.1\r\nHost: rg-pma.production.core.rg-cdn.net\r\n\r\n', 8)
add('ORIGIN-slash-aws', b'GET / HTTP/1.1\r\nHost: rg-pma.production.aws.rewardgateway.net\r\n\r\n', 8)
add('ORIGIN-slash-ip', b'GET / HTTP/1.1\r\nHost: 52.49.32.208\r\n\r\n', 8)

out = [None] * len(jobs)
with ThreadPoolExecutor(max_workers=16) as ex:
    futs = {ex.submit(raw, ip, port, data, to): i for i, (name, ip, port, data, to) in enumerate(jobs)}
    for fu, i in futs.items():
        try:
            out[i] = fu.result(timeout=45)
        except Exception as e:
            out[i] = 'JOBERR %s' % type(e).__name__
for (name, *_), line in zip(jobs, out):
    print(name, '=>', line)
print('DONE')
