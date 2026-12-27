import socket

def raw(ip, port, req, timeout=14):
    try:
        s = socket.create_connection((ip, port), timeout=6)
        s.settimeout(timeout); s.sendall(req)
        d = b''
        while len(d) < 1200:
            try:
                c = s.recv(600)
            except socket.timeout:
                return 'TO t=%d' % timeout, d[:160].decode('latin1', 'replace')
            if not c: break
            d += c
        s.close()
        lines = d.split(b'\r\n')
        st = lines[0].decode('latin1', 'replace')[:40]
        srv = ''
        for l in lines[1:20]:
            ll = l.decode('latin1', 'replace')
            if ll.lower().startswith(('server:', 'x-squid-error:', 'location:')): srv += ll[:60] + ';'
        body = b''
        if b'\r\n\r\n' in d: body = d.split(b'\r\n\r\n', 1)[1]
        return st + ' | ' + srv, body[:110].decode('latin1', 'replace').replace('\n', ' ')
    except Exception as e:
        return 'ERR ' + repr(e)[:70], ''

def geth(ip, host):
    return ('GET / HTTP/1.1\r\nHost: %s\r\nUser-Agent: curl/7.88\r\nConnection: close\r\nAccept: */*\r\n\r\n' % host).encode()

IPs = ['3.33.252.102', '15.197.228.68', '52.223.15.82', '3.33.145.221', '76.223.26.67', '13.248.156.111',
       '3.33.252.50', '52.223.15.50', '3.33.145.50', '15.197.228.50', '76.223.26.50', '13.248.156.50',
       '54.171.89.42', '65.82.130.131', '104.18.31.19']
print('== IP intercept map (port 80) ==', flush=True)
for ip in IPs:
    st, b = raw(ip, 80, geth(ip, ip), timeout=5)
    print(ip, st, 'B=' + b[:60], flush=True)

print('== absolute-URI through intercepted path ==', flush=True)
for ipr, url, hh in [
    ('3.33.252.102', 'http://checkip.amazonaws.com/', 'checkip.amazonaws.com'),
    ('52.223.15.82', 'http://api.ipify.org/', 'api.ipify.org'),
    ('3.33.252.102', 'http://webservices.storedvalue.com/', 'webservices.storedvalue.com'),
    ('3.33.252.102', 'http://10.31.169.148/squid-internal-mgr/info', '10.31.169.148')]:
    req = ('GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: curl/7.88\r\nConnection: close\r\nAccept: */*\r\n\r\n' % (url, hh)).encode()
    st, b = raw(ipr, 80, req, timeout=14)
    print(ipr, url, '=>', st, 'B=' + b[:120], flush=True)
print('END', flush=True)
