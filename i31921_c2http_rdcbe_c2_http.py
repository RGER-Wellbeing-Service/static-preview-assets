#!/usr/bin/env python3
import socket, ssl, time, zlib, base64, concurrent.futures

HOSTS=['svc-cert.storedvalue.com','svc-dev.storedvalue.com','svc-qa.storedvalue.com','webservices-cert.storedvalue.com']
OUT=[]
def P(*a): OUT.append(' '.join(str(x) for x in a))

def raw(host,port,path='/',tls=False,timeout=6,method='GET',extra=''):
    try:
        t0=time.time()
        s=socket.create_connection((host,port),timeout=timeout)
        if tls:
            ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
            s=ctx.wrap_socket(s,server_hostname=host)
        req=(method+' '+path+' HTTP/1.1\r\nHost: '+host+'\r\nUser-Agent: Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36\r\nAccept: */*\r\nConnection: close\r\n'+extra+'\r\n')
        s.sendall(req.encode()); s.settimeout(timeout)
        data=b''
        while len(data)<20000:
            try: d=s.recv(8192)
            except socket.timeout: break
            if not d: break
            data+=d
        s.close()
        head=data.split(b'\r\n\r\n',1)[0].decode('latin1','replace')
        b=data.split(b'\r\n\r\n',1)[1] if b'\r\n\r\n' in data else b''
        return '%.1fs st=%s len=%d | %s | body=%r'%(time.time()-t0,head.split('\r\n')[0] if head else '',len(data),head.replace('\r\n',' || ')[:300],b[:160])
    except Exception as e:
        return 'ERR %s: %s'%(type(e).__name__,str(e)[:100])

def job(args):
    h,scheme=args
    if scheme=='https':
        return 'HTTPS %s : %s'%(h, raw(h,443,'/',tls=True,timeout=6))
    else:
        return 'HTTP  %s : %s'%(h, raw(h,80,'/',tls=False,timeout=6))

tasks=[(h,s) for h in HOSTS for s in ('https','http')]
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
    for r in ex.map(job, tasks):
        OUT.append(r)
z=zlib.compress(('\n'.join(OUT)).encode())
print('ZB64', base64.b64encode(z).decode())
