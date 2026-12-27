import socket, time
from concurrent.futures import ThreadPoolExecutor

IP0 = '52.49.32.208'

def req(data, timeout=8, maxread=2000):
    t0 = time.time()
    try:
        s = socket.create_connection((IP0, 80), timeout=4)
        s.settimeout(timeout)
        s.sendall(data)
        d = b''
        while True:
            try:
                x = s.recv(65536)
            except socket.timeout:
                d += b'<TIMEOUT>'
                break
            if not x: break
            d += x
            if len(d) > maxread: break
        s.close()
        return d, time.time() - t0
    except Exception as e:
        return ('ERR %s %s' % (type(e).__name__, str(e)[:50])).encode(), time.time() - t0

tests = [
    ('C-10-noHost', b'CONNECT example.com:443 HTTP/1.0\r\n\r\n', 6),
    ('C-11-hostmatch', b'CONNECT example.com:443 HTTP/1.1\r\nHost: example.com\r\n\r\n', 6),
    ('C-11-hostport', b'CONNECT example.com:443 HTTP/1.1\r\nHost: example.com:443\r\n\r\n', 6),
    ('C-11-nohost', b'CONNECT example.com:443 HTTP/1.1\r\n\r\n', 6),
    ('GET-1.1.1.1', b'GET http://1.1.1.1/ HTTP/1.1\r\nHost: 1.1.1.1\r\nConnection: close\r\n\r\n', 25),
    ('GET-3.250.243.117', b'GET http://3.250.243.117/ HTTP/1.1\r\nHost: 3.250.243.117\r\nConnection: close\r\n\r\n', 25),
    ('GET-10.32.171.75-80', b'GET http://10.32.171.75:80/ HTTP/1.1\r\nHost: 10.32.171.75\r\nConnection: close\r\n\r\n', 15),
    ('GET-10.32.171.75-3306', b'GET http://10.32.171.75:3306/ HTTP/1.1\r\nHost: 10.32.171.75\r\nConnection: close\r\n\r\n', 15),
    ('C-10.32.171.75-3306', b'CONNECT 10.32.171.75:3306 HTTP/1.1\r\nHost: 10.32.171.75:3306\r\n\r\n', 6),
    ('GET-169.254.169.254-30', b'GET http://169.254.169.254/latest/meta-data/ HTTP/1.1\r\nHost: 169.254.169.254\r\nConnection: close\r\n\r\n', 30),
]

out = [None] * len(tests)
with ThreadPoolExecutor(max_workers=10) as ex:
    futs = [ex.submit(req, data, to) for _, data, to in tests]
    for i, fu in enumerate(futs):
        out[i] = fu.result(timeout=45)
for (name, _, _), (d, dt) in zip(tests, out):
    b = d.split(b'\r\n\r\n', 1)[1] if b'\r\n\r\n' in d else b''
    print(name, '=>', d[:160].decode('latin1', 'replace').replace('\r', '|').replace('\n', '|'), 'BODY', b[:150].decode('utf8', 'replace').replace('\r', ' ').replace('\n', ' '), '%.1fs' % dt)
print('DONE')
