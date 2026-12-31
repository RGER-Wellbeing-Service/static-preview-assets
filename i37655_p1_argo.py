import socket, ssl, time
HOSTS = ['argocd.prod.tangocard.com','argocd.qa.tangocard.com','argocd.sandbox.tangocard.com',
         'argocd.gamma.tangocard.com','argocd.dataengineering-prod.tangocard.com','hasura.qa.tangocard.com']
CTX = ssl.create_default_context(); CTX.check_hostname=False; CTX.verify_mode=ssl.CERT_NONE

def one(ip, host, path='/api/v1/version'):
    t0=time.time()
    try:
        s=socket.create_connection((ip,443), timeout=6)
    except Exception as e:
        return 'TCPFAIL:%s' % repr(e)[:60]
    try:
        ss=CTX.wrap_socket(s, server_hostname=host, timeout=8)
        ss.sendall(('GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\nConnection: close\r\n\r\n' % (path, host)).encode())
        buf=b''
        while len(buf)<20000:
            d=ss.recv(4096)
            if not d: break
            buf+=d
        ss.close()
        head, _, body = buf.partition(b'\r\n\r\n')
        hd=head.decode('latin1','replace').split('\r\n')
        status=hd[0] if hd else ''
        srv=[x for x in hd if x.lower().startswith('server:')]
        loc=[x for x in hd if x.lower().startswith('location:')]
        return 'OK %s len=%d %s %s body=%s' % (status, len(body), srv[:1], loc[:1], body[:90].decode('latin1','replace').replace('\n',' '))
    except Exception as e:
        return 'TLSFAIL:%s' % repr(e)[:80]
    finally:
        try: s.close()
        except: pass

for h in HOSTS:
    try:
        infos=socket.getaddrinfo(h,443,proto=socket.IPPROTO_TCP)
        ips=sorted(set(i[4][0] for i in infos))
    except Exception as e:
        print('DNSFAIL|%s|%s' % (h, repr(e)[:60])); continue
    print('DNS|%s|%s' % (h, ','.join(ips)))
    for ip in ips[:4]:
        print('P|%s|%s|%s' % (h, ip, one(ip, h)))
    sys.stdout.flush() if False else None
