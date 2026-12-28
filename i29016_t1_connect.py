import socket, time
from concurrent.futures import ThreadPoolExecutor

IPS = ['52.49.32.208', '63.32.253.39', '52.211.245.58']
IP0 = IPS[0]

def raw(ip, data, timeout=8, maxread=1200):
    t0 = time.time()
    try:
        s = socket.create_connection((ip, 80), timeout=4)
        s.settimeout(timeout)
        s.sendall(data)
        d = b''
        while True:
            try:
                x = s.recv(8192)
            except socket.timeout:
                d += b'<TIMEOUT>'
                break
            if not x: break
            d += x
            if len(d) > maxread: break
        s.close()
        body = d.split(b'\r\n\r\n', 1)[1] if b'\r\n\r\n' in d else b''
        head = d.split(b'\r\n\r\n', 1)[0]
        return head[:200].decode('latin1','replace').replace('\r','|').replace('\n','|') + ' BODY=' + body[:260].decode('utf8','replace').replace('\r',' ').replace('\n',' ') + ' %.1fs' % (time.time()-t0)
    except Exception as e:
        return 'ERR %s %s %.1fs' % (type(e).__name__, str(e)[:60], time.time()-t0)

tests = [
 ('C-nohost-11',       b'CONNECT example.com:443 HTTP/1.1\r\n\r\n', 8),
 ('C-nohost-10',       b'CONNECT example.com:443 HTTP/1.0\r\n\r\n', 8),
 ('C-hostmatch',       b'CONNECT example.com:443 HTTP/1.1\r\nHost: example.com\r\n\r\n', 8),
 ('C-hostport',        b'CONNECT example.com:443 HTTP/1.1\r\nHost: example.com:443\r\n\r\n', 8),
 ('C-hostupper',       b'CONNECT example.com:443 HTTP/1.1\r\nHost: EXAMPLE.COM\r\n\r\n', 8),
 ('C-hostdot',         b'CONNECT example.com:443 HTTP/1.1\r\nHost: example.com.\r\n\r\n', 8),
 ('C-hostdup',         b'CONNECT example.com:443 HTTP/1.1\r\nHost: example.com\r\nHost: evil.com\r\n\r\n', 8),
 ('C-samehost-443',    b'CONNECT rg-pma.production.core.rg-cdn.net:443 HTTP/1.1\r\nHost: rg-pma.production.core.rg-cdn.net\r\n\r\n', 8),
 ('C-samehost80',      b'CONNECT rg-pma.production.core.rg-cdn.net:80 HTTP/1.1\r\nHost: rg-pma.production.core.rg-cdn.net\r\n\r\n', 8),
 ('C-localhost3306',   b'CONNECT localhost:3306 HTTP/1.1\r\nHost: localhost\r\n\r\n', 8),
 ('C-1273306',         b'CONNECT 127.0.0.1:3306 HTTP/1.1\r\nHost: 127.0.0.1:3306\r\n\r\n', 8),
 ('C-ex-80',           b'CONNECT example.com:80 HTTP/1.1\r\nHost: example.com:80\r\n\r\n', 8),
 ('C-abs-uri',         b'CONNECT http://example.com/ HTTP/1.1\r\nHost: example.com\r\n\r\n', 8),
 ('C-host-empty',      b'CONNECT example.com:443 HTTP/1.1\r\nHost:\r\n\r\n', 8),
 ('C-09',              b'CONNECT example.com:443\r\n\r\n', 8),
]

out = [None]*len(tests)
with ThreadPoolExecutor(max_workers=15) as ex:
    futs = [ex.submit(raw, IP0, data, to) for _, data, to in tests]
    for i, fu in enumerate(futs):
        try: out[i] = fu.result(timeout=40)
        except Exception as e: out[i] = 'JOBERR ' + type(e).__name__
for (name,_,_), line in zip(tests, out):
    print(name, '=>', line)
print('DONE')
