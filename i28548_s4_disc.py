import socket, time, re
from concurrent.futures import ThreadPoolExecutor
IP='52.49.32.208'
def do(name, data, timeout=10, wait_body=False):
    t0=time.time()
    try:
        s=socket.create_connection((IP,80),timeout=4); s.settimeout(timeout)
        s.sendall(data)
        d=b''
        while True:
            try: x=s.recv(4096)
            except socket.timeout: d+=b'<TIMEOUT>'; break
            if not x: break
            d+=x
            if len(d)>1500: break
        s.close()
        head=d.split(b'\r\n\r\n')[0]
        body=d.split(b'\r\n\r\n',1)[1] if b'\r\n\r\n' in d else b''
        line=head.split(b'\r\n')[0].decode('latin1')
        m=re.search(rb'X-Squid-Error: (\S+)', head)
        err=m.group(1).decode() if m else ''
        binfo=''
        if wait_body and b'<TIMEOUT>' not in d:
            binfo=' BODY='+body[:120].decode('utf8','replace').replace('\n',' ').replace('\r',' ')
        return '%s => %s [%s]%s %.1fs'%(name, line, err, binfo, time.time()-t0)
    except Exception as e:
        return '%s => ERR %s %s %.1fs'%(name, type(e).__name__, str(e)[:40], time.time()-t0)

def C(tgt, host, ver='1.1'):
    h='Host: %s\r\n'%host if host is not None else ''
    return ('CONNECT %s HTTP/%s\r\n%sUser-Agent: Mozilla/5.0\r\n\r\n'%(tgt,ver,h)).encode()
def G(url, host, ver='1.1'):
    h='Host: %s\r\n'%host if host is not None else ''
    return ('GET %s HTTP/%s\r\n%sUser-Agent: Mozilla/5.0\r\nConnection: close\r\n\r\n'%(url,ver,h)).encode()

jobs=[
 ('A-C-self443-hIP', C('52.49.32.208:443','52.49.32.208'), 10),
 ('B-C-self443-hIP-1.0', C('52.49.32.208:443','52.49.32.208','1.0'), 10),
 ('C-C-10.32.171.75:443-hself', C('10.32.171.75:443','10.32.171.75'), 10),
 ('D-C-10.32.175.64:443-hself', C('10.32.175.64:443','10.32.175.64'), 10),
 ('E-C-3.250.243.117:443-hself', C('3.250.243.117:443','3.250.243.117'), 12),
 ('F-C-ex-hEx-full', C('example.com:443','example.com'), 8),
 ('G-G-3.250/', G('http://3.250.243.117/','3.250.243.117'), 12),
 ('H-G-10.32.171.75/', G('http://10.32.171.75/','10.32.171.75'), 12),
 ('I-C-svsNAME-hself', C('webservices.storedvalue.com:443','webservices.storedvalue.com'), 12),
 ('J-C-10.32.171.75:3306-hself', C('10.32.171.75:3306','10.32.171.75'), 8),
 ('K-G-ex-hEx', G('http://example.com/','example.com'), 12),
 ('L-C-10.32.250.179:443-hself', C('10.32.250.179:443','10.32.250.179'), 10),
]
out=[None]*len(jobs)
with ThreadPoolExecutor(max_workers=12) as ex:
    futs={ex.submit(do, j[0], j[1], j[2], True): i for i,j in enumerate(jobs)}
    for f in futs:
        i=futs[f]
        try: out[i]=f.result(timeout=40)
        except Exception as e: out[i]='JOBERR %s'%type(e).__name__
for o in out: print(o)
print('DONE')
