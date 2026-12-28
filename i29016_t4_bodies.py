import socket, time
IP0='52.49.32.208'
def raw(data, timeout=5, maxread=1500):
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
        return d, time.time()-t0
    except Exception as e:
        return ('ERR %s %s'%(type(e).__name__,str(e)[:60])).encode(), time.time()-t0

cases=[
 ('C-ex443-Hex', b'CONNECT example.com:443 HTTP/1.1\r\nHost: example.com\r\n\r\n'),
 ('C-rg443-Hrg', b'CONNECT rg-pma.production.core.rg-cdn.net:443 HTTP/1.1\r\nHost: rg-pma.production.core.rg-cdn.net\r\n\r\n'),
 ('C-rg80-Hrg',  b'CONNECT rg-pma.production.core.rg-cdn.net:80 HTTP/1.1\r\nHost: rg-pma.production.core.rg-cdn.net\r\n\r\n'),
 ('G-rg-Hrg',    b'GET http://rg-pma.production.core.rg-cdn.net/ HTTP/1.1\r\nHost: rg-pma.production.core.rg-cdn.net\r\nConnection: close\r\n\r\n'),
 ('G-ex-Hrg',    b'GET http://example.com/ HTTP/1.1\r\nHost: rg-pma.production.core.rg-cdn.net\r\nConnection: close\r\n\r\n'),
]
for n,data in cases:
    d,dt=raw(data)
    print('#####',n,'%.1fs'%dt)
    print(d[:1100].decode('utf8','replace').replace('\r',''))
print('DONE')
