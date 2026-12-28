import socket, re
IPS=['52.49.32.208','63.32.253.39','52.211.245.58']
def mgr(what, ip, timeout=5, maxread=300000):
    try:
        s=socket.create_connection((ip,80),timeout=3); s.settimeout(timeout)
        s.sendall(('GET cache_object://localhost/%s HTTP/1.1\r\nHost: localhost\r\nUser-Agent: Mozilla/5.0\r\nConnection: close\r\n\r\n'%what).encode())
        d=b''
        while True:
            x=s.recv(65536)
            if not x: break
            d+=x
            if len(d)>maxread: break
        s.close()
        return d.split(b'\r\n\r\n',1)[1] if b'\r\n\r\n' in d else d
    except Exception as e:
        return ('ERR %s'%e).encode()
for ip in IPS:
    a=mgr('active_requests', ip).decode('utf8','replace')
    c=mgr('client_list', ip).decode('utf8','replace')
    i=mgr('info', ip).decode('utf8','replace')
    conns=len(re.findall(r'Connection: 0x', a))
    cli=re.findall(r'Address: (\S+)', c)
    req=re.search(r'Number of HTTP requests received:\s*(\d+)', i)
    print('IP', ip, 'active_conns', conns, 'clients', len(cli), cli[:12], 'http_reqs', req.group(1) if req else '?')
