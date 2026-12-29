#!/usr/bin/env python3
import socket, ssl, time, zlib, base64, sys
OUT=[]
def P(*a): OUT.append(' '.join(str(x) for x in a))

HOSTS=['svc-cert.storedvalue.com','svc-dev.storedvalue.com','svc-qa.storedvalue.com','webservices-cert.storedvalue.com','svc.storedvalue.com','webservices.storedvalue.com']

def dns(host):
    try: return sorted(set(x[4][0] for x in socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)))
    except Exception as e: return 'ERR %s %s'%(type(e).__name__,str(e)[:60])

def tcp(ip,port,t=2.5):
    s=socket.socket(); s.settimeout(t); st=time.time()
    try:
        s.connect((ip,port)); dt=time.time()-st; s.close(); return 'OPEN %.2fs'%dt
    except Exception as e: return 'FAIL %s %s'%(type(e).__name__,str(e)[:50])

def raw(ip,port,host,path='/',tls=False,sni=None,timeout=7,extra='',method='GET',body=None):
    try:
        s=socket.create_connection((ip,port),timeout=timeout)
        if tls:
            ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
            s=ctx.wrap_socket(s,server_hostname=sni or host)
        req=(method+' '+path+' HTTP/1.1\r\nHost: '+host+'\r\nUser-Agent: Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36\r\nAccept: */*\r\nConnection: close\r\n'+extra)
        if body is not None:
            req+='Content-Length: %d\r\nContent-Type: application/json\r\n'%len(body)
        req+='\r\n'+(body or '')
        s.sendall(req.encode()); s.settimeout(timeout)
        data=b''
        while len(data)<30000:
            try: d=s.recv(8192)
            except socket.timeout: break
            if not d: break
            data+=d
        s.close()
        head=data.split(b'\r\n\r\n',1)[0].decode('latin1','replace')
        b=data.split(b'\r\n\r\n',1)[1] if b'\r\n\r\n' in data else b''
        return 'st=%s len=%d | %s | body=%r'%(head.split('\r\n')[0] if head else '',len(data),head.replace('\r\n',' || ')[:280],b[:200])
    except Exception as e:
        return 'ERR %s: %s'%(type(e).__name__,str(e)[:90])

for h in HOSTS:
    P('###',h,'DNS',dns(h))
    for ip in (dns(h) if isinstance(dns(h),list) else []):
        P('  ip',ip,'80:',tcp(ip,80),'443:',tcp(ip,443),'8443:',tcp(ip,8443))
        if 'OPEN' in tcp(ip,443):
            P('  HTTPS / :',raw(ip,443,h,'/',tls=True,timeout=8))
        if 'OPEN' in tcp(ip,80):
            P('  HTTP / :',raw(ip,80,h,'/',tls=False,timeout=8))
        break

z=zlib.compress(('\n'.join(OUT)).encode())
print('ZB64', base64.b64encode(z).decode())
