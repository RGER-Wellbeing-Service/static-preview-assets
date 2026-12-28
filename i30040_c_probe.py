import socket, re
POOLS={'rg':['52.49.32.208','63.32.253.39','52.211.245.58'],'tp':['10.31.169.148','10.31.221.97','10.31.242.36']}
def mgr(ipp, what, timeout=4, maxread=300000):
    try:
        s=socket.create_connection((ipp,80), timeout=3); s.settimeout(timeout)
        s.sendall(('GET cache_object://localhost/%s HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n'%what).encode())
        d=b''
        while True:
            x=s.recv(65536)
            if not x: break
            d+=x
            if len(d)>maxread: break
        s.close()
        return d.split(b'\r\n\r\n',1)[1] if b'\r\n\r\n' in d else d
    except Exception as e:
        return None
for side, ips in POOLS.items():
    for ip in ips:
        inf=mgr(ip,'info', timeout=4)
        if inf is None:
            print('PROBE %s %s DOWN'%(side,ip)); continue
        t=inf.decode('utf8','replace')
        req=re.search(r'Number of HTTP requests received:\s*(\d+)', t)
        cli=re.search(r'Number of clients accessing cache:\s*(\d+)', t)
        act=mgr(ip,'active_requests', timeout=4)
        n='?'
        if act is not None:
            n=str(act.count(b'\nConnection: '))
        print('PROBE %s %s ok http_reqs=%s clients=%s active_conns=%s'%(side,ip,req.group(1) if req else '?', cli.group(1) if cli else '?', n))
