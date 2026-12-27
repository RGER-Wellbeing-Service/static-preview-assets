import socket, ssl

IP = '52.48.213.89'
RX = 'xexec-redirects.production.core.rg-cdn.net'

def raw(ip, sni, host, path='/', t=5.0, mx=1200):
    try:
        s = socket.create_connection((ip, 443), timeout=t); s.settimeout(t)
        cs = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); cs.check_hostname = False; cs.verify_mode = ssl.CERT_NONE
        s = cs.wrap_socket(s, server_hostname=sni)
        s.sendall(('GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nConnection: close\r\n\r\n' % (path, host)).encode())
        d = b''
        while len(d) < mx:
            try: x = s.recv(4096)
            except Exception: break
            if not x: break
            d += x
        s.close()
        head, _, body = d.partition(b'\r\n\r\n')
        lines = head.decode('latin1', 'replace').split('\r\n')
        loc = ''
        for l in lines[1:]:
            if l.lower().startswith('location:'): loc = l.split(':', 1)[1].strip()
        return (lines[0] if lines else 'EMPTY')[:40], loc[:90], len(body)
    except Exception as e:
        return 'ERR %s' % type(e).__name__, '', 0

print('== SNI/HOST mismatch')
combos = [
    ('xexec.com', RX), (RX, 'xexec.com'), ('xexec.com', 'www.xexec.com'), ('xexec.com', 'onealliancegem.co.uk'),
    ('onealliancegem.co.uk', 'xexec.com'), ('xexec.com', 'rg-xexec-redirects.production.core.rg-cdn.net'),
    ('xexec.com', 'www.rg-xexec-redirects.production.core.rg-cdn.net'), ('xexec-redirects.production.core.rg-cdn.net', 'localhost'),
    ('xexec.com', 'localhost'),
]
for sni, host in combos:
    st, loc, ln = raw(IP, sni, host)
    print('S', sni[:20], '|', host[:36], '=>', st, '| LOC=' + loc[:70], 'len=%d' % ln)

print('== port80 host combo')
def raw80(host, path='/'):
    try:
        s = socket.create_connection((IP, 80), timeout=5); s.settimeout(5)
        s.sendall(('GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nConnection: close\r\n\r\n' % (path, host)).encode())
        d = s.recv(2000); s.close()
        head = d.partition(b'\r\n\r\n')[0].decode('latin1', 'replace').split('\r\n')
        loc = ''
        for l in head[1:]:
            if l.lower().startswith('location:'): loc = l.split(':', 1)[1].strip()
        return head[0][:36], loc[:80]
    except Exception as e:
        return 'ERR ' + type(e).__name__, ''
for host in [RX, 'xexec.com', 'localhost', 'default']:
    print('P80', host[:40], '=>', raw80(host)[0], '|', raw80(host)[1][:60])
print('DONE')
