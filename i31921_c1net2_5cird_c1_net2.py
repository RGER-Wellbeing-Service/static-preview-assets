#!/usr/bin/env python3
import socket, ssl, time, zlib, base64, concurrent.futures

HOSTS=['svc-cert.storedvalue.com','svc-dev.storedvalue.com','svc-qa.storedvalue.com','webservices-cert.storedvalue.com','svc.storedvalue.com','webservices.storedvalue.com']
OUT=[]
def P(*a): OUT.append(' '.join(str(x) for x in a))

def dns(host):
    try:
        infos=socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
        return sorted(set(x[4][0] for x in infos))
    except Exception as e:
        return 'ERR %s %s'%(type(e).__name__,str(e)[:60])

def tcp(ip,port,t=1.6):
    s=socket.socket(); s.settimeout(t); st=time.time()
    try:
        s.connect((ip,port)); dt=time.time()-st; s.close(); return 'OPEN %.2fs'%dt
    except Exception as e:
        return 'FAIL %s'%(type(e).__name__)

def one_host(h):
    ip=dns(h)
    lines=['### %s DNS %s'%(h,ip)]
    if isinstance(ip,list):
        for i in ip[:2]:
            res=[]
            for p in (80,443,8443):
                res.append('%d=%s'%(p,tcp(i,p)))
            lines.append('  %s %s'%(i,' '.join(res)))
    return '\n'.join(lines)

def main():
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for r in ex.map(one_host, HOSTS):
            OUT.append(r)
    z=zlib.compress(('\n'.join(OUT)).encode())
    print('ZB64', base64.b64encode(z).decode())
main()
