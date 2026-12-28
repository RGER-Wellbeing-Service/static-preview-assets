import socket, time
from concurrent.futures import ThreadPoolExecutor
IP0='52.49.32.208'
def raw(data, timeout=25, maxread=1200):
    t0=time.time()
    try:
        s=socket.create_connection((IP0,80),timeout=4); s.settimeout(timeout); s.sendall(data)
        d=b''
        while True:
            try: x=s.recv(8192)
            except socket.timeout: d+=b'<TIMEOUT>'; break
            if not x: break
            d+=x
            if len(d)>maxread: break
        s.close()
        head=d[:300].decode('latin1','replace').replace('\r','|').replace('\n','|')
        return head+' %.1fs'%(time.time()-t0)
    except Exception as e:
        return 'ERR %s %s %.1fs'%(type(e).__name__,str(e)[:50],time.time()-t0)

def c(tgt, extra=''):
    return ('CONNECT %s HTTP/1.1\r\n%s\r\n'%(tgt,extra)).encode()

tests=[
 ('nohost-ex443',      c('example.com:443'), 25),
 ('nohost-3.250.243.117-443', c('3.250.243.117:443'), 25),
 ('nohost-1.1.1.1-443', c('1.1.1.1:443'), 25),
 ('nohost-rg443',      c('rg-pma.production.core.rg-cdn.net:443'), 25),
 ('nohost-ext80',      c('example.com:80'), 25),
 ('nohost-127-443',    c('127.0.0.1:443'), 15),
 ('nohost-svs-443',    c('webservices.storedvalue.com:443'), 25),
]
out=[None]*len(tests)
with ThreadPoolExecutor(max_workers=7) as ex:
    f=[ex.submit(raw,d,t) for _,d,t in tests]
    for i,fu in enumerate(f):
        try: out[i]=fu.result(timeout=60)
        except Exception as e: out[i]='JOBERR '+type(e).__name__
for (n,_,_),l in zip(tests,out): print(n,'=>',l)
print('DONE')
