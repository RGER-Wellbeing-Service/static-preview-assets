import socket, time
from concurrent.futures import ThreadPoolExecutor

IP0='52.49.32.208'

def raw(data, timeout=8, maxread=900):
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
        head=d.split(b'\r\n\r\n',1)[0][:180].decode('latin1','replace').replace('\r','|').replace('\n','|')
        return head + ' %.1fs'%(time.time()-t0)
    except Exception as e:
        return 'ERR %s %s %.1fs'%(type(e).__name__,str(e)[:50],time.time()-t0)

def c(tgt, host, extra=''):
    return ('CONNECT %s HTTP/1.1\r\nHost: %s\r\n%s\r\n' % (tgt, host, extra)).encode()

tests=[
 ('rg443_Hrg',       c('rg-pma.production.core.rg-cdn.net:443','rg-pma.production.core.rg-cdn.net'), 8),
 ('rg8443_Hrg',      c('rg-pma.production.core.rg-cdn.net:8443','rg-pma.production.core.rg-cdn.net'), 8),
 ('rg80_Hrg',        c('rg-pma.production.core.rg-cdn.net:80','rg-pma.production.core.rg-cdn.net'), 8),
 ('ip443_Hip',       c('52.49.32.208:443','52.49.32.208'), 8),
 ('ip443_Hrg',       c('52.49.32.208:443','rg-pma.production.core.rg-cdn.net'), 8),
 ('ex443_Hrg',       c('example.com:443','rg-pma.production.core.rg-cdn.net'), 8),
 ('ex443_Hip',       c('example.com:443','52.49.32.208'), 8),
 ('ex443_Hrgport',   c('example.com:443','rg-pma.production.core.rg-cdn.net:80'), 8),
 ('1111_443_Hrg',    c('1.1.1.1:443','rg-pma.production.core.rg-cdn.net'), 8),
 ('ex8443_Hrg',      c('example.com:8443','rg-pma.production.core.rg-cdn.net'), 8),
 ('ex443_Hex',       c('example.com:443','example.com'), 8),
]
out=[None]*len(tests)
with ThreadPoolExecutor(max_workers=11) as ex:
    f=[ex.submit(raw,d,to) for _,d,to in tests]
    for i,fu in enumerate(f):
        try: out[i]=fu.result(timeout=30)
        except Exception as e: out[i]='JOBERR '+type(e).__name__
for (n,_,_),l in zip(tests,out): print(n,'=>',l)
print('DONE')
