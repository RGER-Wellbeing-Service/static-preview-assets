import socket, ssl, time, re
from concurrent.futures import ThreadPoolExecutor

IP='52.49.32.208'

def do(name, data, timeout=9, tls_sni=None, follow=None):
    t0=time.time()
    try:
        s=socket.create_connection((IP,80),timeout=4); s.settimeout(timeout)
        s.sendall(data)
        d=b''
        while b'\r\n\r\n' not in d:
            x=s.recv(4096)
            if not x: break
            d+=x
        head=d.split(b'\r\n\r\n')[0].decode('latin1','replace')
        line=head.split('\r\n')[0]
        err=''
        m=re.search(r'X-Squid-Error: (\S+)', head)
        if m: err=m.group(1)
        extra=''
        if line.startswith('HTTP/1.1 200'):
            if tls_sni:
                try:
                    ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
                    ss=ctx.wrap_socket(s, server_hostname=tls_sni)
                    cert=ss.getpeercert(binary_form=True)
                    extra=' TLSOK; '
                    try:
                        ss.sendall(('GET / HTTP/1.1\r\nHost: %s\r\nConnection: close\r\n\r\n'%tls_sni).encode())
                        r=ss.recv(500)
                        extra+=repr(r[:120])
                    except Exception as e: extra+=' reerr %s'%str(e)[:40]
                except Exception as e: extra+=' TLSErr %s'%str(e)[:60]
            elif follow is not None:
                try:
                    s.sendall(follow); r=s.recv(300); extra+=' GOT '+repr(r[:150])
                except Exception as e: extra+=' ferr %s'%str(e)[:40]
        s.close()
        return '%s => %s [%s] %s (%.1fs)'%(name, line, err, extra, time.time()-t0)
    except Exception as e:
        return '%s => ERR %s %s (%.1fs)'%(name, type(e).__name__, str(e)[:50], time.time()-t0)

def C(tgt, ver='1.0', host=None):
    h = 'Host: %s\r\n'%host if host is not None else ''
    return ('CONNECT %s HTTP/%s\r\n%sUser-Agent: Mozilla/5.0\r\n\r\n'%(tgt,ver,h)).encode()
def G(url, ver='1.0', host=None):
    h = 'Host: %s\r\n'%host if host is not None else ''
    return ('GET %s HTTP/%s\r\n%sUser-Agent: Mozilla/5.0\r\nConnection: close\r\n\r\n'%(url,ver,h)).encode()

jobs=[
 ('C10-3.250.117:443', C('3.250.243.117:443'), 12, None, None),
 ('C10-svsIP:443', C('65.82.130.131:443'), 12, None, None),
 ('C10-tangoIP:443', C('3.254.11.198:443'), 12, None, None),
 ('C10-xoxoIP:443', C('47.131.164.72:443'), 12, None, None),
 ('C10-example:443', C('example.com:443'), 12, None, None),
 ('C10-1.1.1.1:443', C('1.1.1.1:443'), 12, None, None),
 ('C10-10.32.171.75:443', C('10.32.171.75:443'), 10, None, None),
 ('C10-10.32.175.64:443', C('10.32.175.64:443'), 10, None, None),
 ('C10-10.32.250.179:443', C('10.32.250.179:443'), 10, None, None),
 ('C10-10.32.189.18:443', C('10.32.189.18:443'), 10, None, None),
 ('C10-10.32.169.237:443', C('10.32.169.237:443'), 10, None, None),
 ('C11-hostIP-3.250', C('3.250.243.117:443','1.1','52.49.32.208'), 8, None, None),
 ('C10-svsNAME:443', C('webservices.storedvalue.com:443'), 12, None, None),
 ('C10-svsNAME:443-tls', C('webservices.storedvalue.com:443'), 14, 'webservices.storedvalue.com', None),
 ('G10-3.250/', G('http://3.250.243.117/'), 12, None, None),
 ('G10-svsIP/', G('http://65.82.130.131/'), 12, None, None),
]
out=[None]*len(jobs)
with ThreadPoolExecutor(max_workers=16) as ex:
    futs={ex.submit(do, j[0], j[1], j[2], j[3], j[4]): i for i,j in enumerate(jobs)}
    for f in futs: 
        i=futs[f]
        try: out[i]=f.result(timeout=40)
        except Exception as e: out[i]='JOBERR %s'%type(e).__name__
for o in out: print(o)
print('DONE')
