import socket, time
from concurrent.futures import ThreadPoolExecutor
IP0='52.49.32.208'
def raw(data, timeout=6, maxread=700):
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
        st=d.split(b'\r\n',1)[0].decode('latin1','replace').strip()
        ex=''
        i=d.find(b'X-Squid-Error:')
        if i>=0: ex=d[i:i+40].split(b'\r\n')[0].decode('latin1','replace')
        return st+' | '+ex+' | %.1fs'%(time.time()-t0)
    except Exception as e:
        return 'ERR %s %s %.1fs'%(type(e).__name__,str(e)[:40],time.time()-t0)
def c(tgt,host):
    return ('CONNECT %s HTTP/1.1\r\nHost: %s\r\n\r\n'%(tgt,host)).encode()
tests=[
 ('ex80_Hex80', c('example.com:80','example.com:80')),
 ('ex80_Hex',   c('example.com:80','example.com')),
 ('ex443_Hex',  c('example.com:443','example.com')),
 ('ex443_Hex443',c('example.com:443','example.com:443')),
 ('ex8443_Hex8443',c('example.com:8443','example.com:8443')),
 ('ex8080_Hex8080',c('example.com:8080','example.com:8080')),
 ('foo443_Hfoo', c('foo:443','foo')),
 ('foo80_Hfoo',  c('foo:80','foo')),
 ('rg443_Hrg',   c('rg-pma.production.core.rg-cdn.net:443','rg-pma.production.core.rg-cdn.net')),
 ('rg80_Hrg',    c('rg-pma.production.core.rg-cdn.net:80','rg-pma.production.core.rg-cdn.net')),
 ('rg443_Hrg343',c('rg-pma.production.core.rg-cdn.net:443','rg-pma.production.core.rg-cdn.net:443')),
 ('ip443_Hip',   c('52.49.32.208:443','52.49.32.208')),
 ('ip80_Hip80',  c('52.49.32.208:80','52.49.32.208:80')),
]
out=[None]*len(tests)
with ThreadPoolExecutor(max_workers=13) as ex:
    f=[ex.submit(raw,d) for _,d in tests]
    for i,fu in enumerate(f):
        try: out[i]=fu.result(timeout=25)
        except Exception as e: out[i]='JOBERR '+type(e).__name__
for (n,_),l in zip(tests,out): print(n,'=>',l)
print('DONE')
