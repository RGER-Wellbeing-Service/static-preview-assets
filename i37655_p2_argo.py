import socket, ssl, time
HOSTS = ['argocd.prod.tangocard.com','argocd.qa.tangocard.com','argocd.sandbox.tangocard.com',
         'argocd.gamma.tangocard.com','argocd.dataengineering-prod.tangocard.com','hasura.qa.tangocard.com']
CTX = ssl.create_default_context(); CTX.check_hostname=False; CTX.verify_mode=ssl.CERT_NONE
PATHS = ['/', '/api/v1/version', '/api/v1/settings', '/api/v1/applications']

def req(host, path, ip=None):
    try:
        infos=socket.getaddrinfo(host,443,proto=socket.IPPROTO_TCP)
        ip = ip or infos[0][4][0]
        s=socket.create_connection((ip,443), timeout=6)
        s.settimeout(8)
        ss=CTX.wrap_socket(s, server_hostname=host)
        ss.sendall(('GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\nConnection: close\r\n\r\n' % (path, host)).encode())
        buf=b''
        while len(buf)<30000:
            d=ss.recv(4096)
            if not d: break
            buf+=d
        ss.close()
        head,_,body=buf.partition(b'\r\n\r\n')
        hd=head.decode('latin1','replace').split('\r\n')
        status=hd[0] if hd else ''
        def get(name):
            for x in hd[1:]:
                if x.lower().startswith(name+':'): return x.split(':',1)[1].strip()
            return ''
        return 'R|%s|%s|%s|len=%d|ct=%s|loc=%s|srv=%s|b=%s' % (
            host, path, status, len(body), get('content-type')[:40], get('location')[:80], get('server')[:30],
            body[:150].decode('latin1','replace').replace('\n',' ').replace('\r',' '))
    except Exception as e:
        return 'R|%s|%s|ERR|%s' % (host, path, repr(e)[:100])

for h in HOSTS:
    for p in PATHS:
        print(req(h,p))
