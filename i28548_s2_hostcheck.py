import socket, time

IP='52.49.32.208'
def raw(data, timeout=7, maxread=2500, ip=None):
    ip = ip or IP
    try:
        s=socket.create_connection((ip,80),timeout=4); s.settimeout(timeout)
        s.sendall(data)
        d=b''
        while True:
            try: x=s.recv(65536)
            except socket.timeout: d+=b'<TIMEOUT>'; break
            if not x: break
            d+=x
            if len(d)>maxread: break
        s.close(); return d
    except Exception as e:
        return ('ERR %s %s'%(type(e).__name__,str(e)[:60])).encode()

def C(tgt, host, ver='1.1'):
    h = 'Host: %s\r\n' % host if host is not None else ''
    return ('CONNECT %s HTTP/%s\r\n%sUser-Agent: Mozilla/5.0\r\n\r\n' % (tgt, ver, h)).encode()
def G(url, host, ver='1.1'):
    h = 'Host: %s\r\n' % host if host is not None else ''
    return ('GET %s HTTP/%s\r\n%sUser-Agent: Mozilla/5.0\r\nConnection: close\r\n\r\n' % (url, ver, h)).encode()

T=[
 ('C-1.0-nohost', C('example.com:443', None, '1.0'), 8),
 ('C-1.1-hostIP-52', C('example.com:443', '52.49.32.208'), 8),
 ('C-1.1-hostIP-52port', C('example.com:443', '52.49.32.208:80'), 8),
 ('C-1.1-hostrgpma', C('example.com:443', 'rg-pma.production.core.rg-cdn.net'), 8),
 ('C-1.1-hostEx-empty', b'CONNECT example.com:443 HTTP/1.1\r\nHost:\r\n\r\n', 8),
 ('C-1.1-baseline', C('example.com:443', 'example.com'), 6),
 ('C-1.1-3.250-hostIP', C('3.250.243.117:443', '52.49.32.208'), 8),
 ('C-1.1-3.250-hostrgpma', C('3.250.243.117:443', 'rg-pma.production.core.rg-cdn.net'), 8),
 ('C-1.1-10.32-3306-hostIP', C('10.32.171.75:3306', '52.49.32.208'), 8),
 ('C-1.0-10.32-3306-nohost', C('10.32.171.75:3306', None, '1.0'), 8),
 ('C-1.1-self:80-hostIP', C('52.49.32.208:80', '52.49.32.208'), 8),
 ('C-1.1-hostIP-other39', C('example.com:443', '63.32.253.39'), 7),
 ('G-1.1-hostIP-52', G('http://example.com/', '52.49.32.208'), 10),
 ('G-1.0-nohost', G('http://example.com/', None, '1.0'), 10),
 ('G-1.1-3.250-hostIP', G('http://3.250.243.117/', '52.49.32.208'), 10),
 ('G-1.1-10.32-3306-hostIP', G('http://10.32.171.75:3306/', '52.49.32.208'), 8),
 ('G-1.1-rgpma-hostIP', G('http://rg-pma.production.core.rg-cdn.net/', '52.49.32.208'), 8),
]
for name, data, to in T:
    d=raw(data,to)
    print(name,'=>',d[:170].decode('latin1','replace').replace('\r','|').replace('\n','|'))
print('DONE')
