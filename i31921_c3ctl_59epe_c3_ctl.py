#!/usr/bin/env python3
import socket, ssl, time, zlib, base64, concurrent.futures, os
OUT=[]
def raw(host,port,path='/',tls=False,timeout=6,sni=None):
    try:
        t0=time.time()
        s=socket.create_connection((host,port),timeout=timeout)
        if tls:
            ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
            s=ctx.wrap_socket(s,server_hostname=sni or host)
        req=('GET '+path+' HTTP/1.1\r\nHost: '+host+'\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\nConnection: close\r\n\r\n')
        s.sendall(req.encode()); s.settimeout(timeout)
        data=b''
        while len(data)<8000:
            try: d=s.recv(4096)
            except socket.timeout: break
            if not d: break
            data+=d
        s.close()
        head=data.split(b'\r\n\r\n',1)[0].decode('latin1','replace')
        return '%.1fs [%s] %s'%(time.time()-t0, head.split('\r\n')[0] if head else '', head.replace('\r\n',' || ')[:260])
    except Exception as e:
        return 'ERR %s: %s'%(type(e).__name__,str(e)[:90])

def job(a):
    h,tls=a
    return '%s %s -> %s'%('HTTPS' if tls else 'HTTP', h, raw(h, 443 if tls else 80, tls=tls))
tasks=[('svc.storedvalue.com',True),('svc.storedvalue.com',False),('webservices.storedvalue.com',True),('www.google.com',True),('raw.githubusercontent.com',True),('api.github.com',True)]
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
    for r in ex.map(job,tasks): OUT.append(r)
OUT.append('ENV '+ ' | '.join('%s=%s'%(k,v) for k,v in os.environ.items() if 'proxy' in k.lower() or 'PROXY' in k))
z=zlib.compress(('\n'.join(OUT)).encode())
print('ZB64', base64.b64encode(z).decode())
