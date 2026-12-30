import socket, ssl, time, select
def tcp(ip,p,tmo=3.0):
    t0=time.time(); s=socket.socket(); s.settimeout(tmo)
    try: r=s.connect_ex((ip,p)); s.close(); return ('OPEN' if r==0 else 'e%d'%r)+' %.1f'%(time.time()-t0)
    except Exception as e: s.close(); return 'EX:%s'%str(e)[:30]
for ip,p in [('8.8.8.8',7233),('10.99.99.99',7233),('8.8.8.8',53),('1.1.1.1',53),('10.31.0.2',7233),('10.34.0.2',7233)]:
    print('TCP', ip, p, tcp(ip,p))
def udns(ip,q):
    m=b'\x12\x34\x01\x00\x00\x01\x00\x00\x00\x00\x00\x00'+q
    s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); s.settimeout(2.5)
    try:
        s.sendto(m,(ip,53)); d,_=s.recvfrom(512); s.close(); return 'RESP %d %s'%(len(d),d[:20].hex())
    except Exception as e: s.close(); return 'ERR:%s'%str(e)[:40]
for ip in ['10.31.0.2','10.34.0.2','10.32.0.2']:
    q=b'\x07'+b'example'+b'\x03com\x00\x00\x01\x00\x01'
    print('DNS', ip, udns(ip,q))
def tls(ip,tmo=4.0):
    try:
        c=ssl.create_default_context(); c.check_hostname=False; c.verify_mode=ssl.CERT_NONE
        s=c.wrap_socket(socket.create_connection((ip,443),timeout=tmo),server_hostname=ip); s.close(); return 'OK'
    except Exception as e: return 'ERR:%s'%str(e)[:50]
for ip in ['1.1.1.1','185.199.108.133']:
    print('TLS', ip, tls(ip))
def http(ip,port,tmo=10,host=None):
    t0=time.time()
    try:
        s=socket.create_connection((ip,port),timeout=tmo); s.settimeout(tmo)
        s.sendall(('GET / HTTP/1.1\r\nHost: %s\r\nConnection: close\r\n\r\n'%(host or ip)).encode())
        d=s.recv(500); s.close(); return '%.1fs %r'%(time.time()-t0, d[:200])
    except Exception as e: return 'ERR:%s %.1fs'%(str(e)[:40],time.time()-t0)
print('H', http('10.99.99.99',80))
print('H', http('8.8.8.8',80))
print('H', http('10.31.169.148',80,10,'thirdparty-internal-nlb-aa88974c7f98e2cf.elb.eu-west-1.amazonaws.com'))
print('H', http('10.31.162.57',80,10,'worker0.production.wellbeing.priv'))
print('END')
