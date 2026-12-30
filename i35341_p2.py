import socket, select, time, ssl
def multi(T,tmo=3.0):
    t0=time.time(); pend=[]; out={}
    for ip,ps in T:
        for p in ps:
            s=socket.socket(); s.setblocking(False)
            try: r=s.connect_ex((ip,p))
            except Exception: r=-3
            if r==0: out[(ip,p)]='OPEN'; s.close()
            elif r in (115,11): pend.append((s,ip,p))
            else: out[(ip,p)]='e%d'%r; s.close()
    end=t0+tmo
    while pend and time.time()<end:
        _,w,_=select.select([],[x[0] for x in pend],[],max(0,end-time.time()))
        for s in list(w):
            for i,(ss,ip,p) in enumerate(pend):
                if ss is s:
                    e=s.getsockopt(socket.SOL_SOCKET, socket.SO_ERROR)
                    out[(ip,p)]='OPEN' if e==0 else 'e%d'%e
                    s.close(); pend.pop(i); break
    for s,ip,p in pend: out[(ip,p)]='TIMEOUT'; s.close()
    for ip,ps in T: print('TCP', ip, ' '.join('%d:%s'%(p,out[(ip,p)]) for p in ps))
multi([('10.31.99.99',[80,443]),('10.31.199.199',[80,443]),('10.32.99.99',[80,443]),('10.99.99.99',[80,443]),('10.3.1.1',[80,443]),('8.8.8.8',[80,443]),('1.1.1.1',[443])])
def http(ip,port=80,path='/',host=None):
    try:
        s=socket.create_connection((ip,port),timeout=3)
        h='GET %s HTTP/1.1\r\nHost: %s\r\nConnection: close\r\n\r\n'%(path,host or ip)
        s.sendall(h.encode()); s.settimeout(3)
        d=s.recv(400); s.close()
        return repr(d[:250])
    except Exception as e: return 'ERR:%s'%str(e)[:80]
for ip,host in [('10.31.162.57','worker0.production.wellbeing.priv'),('10.31.11.174','10.31.11.174'),('10.34.11.174','10.34.11.174'),('10.3.24.18','10.3.24.18'),('10.31.169.148','thirdparty-internal-nlb-aa88974c7f98e2cf.elb.eu-west-1.amazonaws.com')]:
    print('HTTP', ip, http(ip,80,'/',host)[:260])
def tls(ip):
    try:
        c=ssl.create_default_context(); c.check_hostname=False; c.verify_mode=ssl.CERT_NONE
        s=c.wrap_socket(socket.create_connection((ip,443),timeout=3),server_hostname=ip)
        cert=s.getpeercert(); s.close()
        return 'CN=%s san=%s'%(cert.get('subject'), str(cert.get('subjectAltName'))[:200])
    except Exception as e: return 'ERR:%s'%str(e)[:90]
for ip in ['10.31.11.174','10.34.11.174','10.3.24.18','10.31.169.148']:
    print('TLS', ip, tls(ip)[:260])
print('END')
