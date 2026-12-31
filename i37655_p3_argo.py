import sys, socket, ssl
hosts = sys.argv[1].split(',')
paths = sys.argv[2].split(',') if len(sys.argv) > 2 else ['/api/v1/version','/']
CTX = ssl.create_default_context(); CTX.check_hostname=False; CTX.verify_mode=ssl.CERT_NONE

def req(host, path):
    try:
        infos=socket.getaddrinfo(host,443,proto=socket.IPPROTO_TCP)
        ip=infos[0][4][0]
        s=socket.create_connection((ip,443), timeout=4); s.settimeout(5)
        ss=CTX.wrap_socket(s, server_hostname=host)
        ss.sendall(('GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\nConnection: close\r\n\r\n' % (path, host)).encode())
        buf=b''
        while len(buf)<12000:
            d=ss.recv(4096)
            if not d: break
            buf+=d
        ss.close()
        head,_,body=buf.partition(b'\r\n\r\n')
        hd=head.decode('latin1','replace').split('\r\n')
        def g(n):
            for x in hd[1:]:
                if x.lower().startswith(n+':'): return x.split(':',1)[1].strip()
            return ''
        print('R|%s|%s|%s|%d|ct=%s|loc=%s|srv=%s|b=%s' % (host, path, hd[0] if hd else '?', len(body),
            g('content-type')[:40], g('location')[:70], g('server')[:25],
            body[:170].decode('latin1','replace').replace('\n',' ').replace('\r',' ')), flush=True)
    except Exception as e:
        print('R|%s|%s|ERR|%s' % (host, path, repr(e)[:90]), flush=True)

for h in hosts:
    for p in paths:
        req(h,p)
