import socket, time, select
def icmp_hops(ip, port, maxh=5, tmo=0.9):
    rs=socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_ICMP); rs.setblocking(False)
    hops=[]
    for ttl in range(1,maxh+1):
        s=socket.socket(); s.setsockopt(socket.IPPROTO_IP, socket.IP_TTL, ttl); s.settimeout(tmo)
        try: r=s.connect_ex((ip,port))
        except Exception: r=-1
        got=None; end=time.time()+0.5
        while time.time()<end:
            rd,_,_=select.select([rs],[],[],0.2)
            if not rd: continue
            try: d=rs.recvfrom(2000)[0]
            except Exception: break
            if len(d)<36: continue
            ihl=(d[0]&0xf)*4; emb=d[ihl+8:ihl+8+20]
            if socket.inet_ntoa(emb[16:20])!=ip: continue
            if d[ihl]==11: got=('TE',socket.inet_ntoa(d[12:16])); break
            if d[ihl]==3: got=('UN%d'%d[ihl+1],socket.inet_ntoa(d[12:16])); break
        s.close()
        hops.append('%d:%s'%(ttl, got[1] if got else ('OK' if r==0 else '-')))
        if r==0: break
    rs.close(); return ' '.join(hops)
for ip,port in [('10.31.169.148',80),('10.31.99.99',80),('10.32.160.89',80),('8.8.8.8',443)]:
    print('TR', ip, port, icmp_hops(ip,port))
for ip,p in [('10.31.169.148',4222),('10.31.169.148',7233)]:
    t0=time.time(); s=socket.socket(); s.settimeout(12); r=s.connect_ex((ip,p)); s.close()
    print('LONG', ip, p, r, round(time.time()-t0,1))
names=['temporal.staging.wellbeing.priv','nats.staging.wellbeing.priv','pgread.staging.wellbeing.priv','pgwrite.staging.wellbeing.priv','otel.staging.wellbeing.priv','temporal.production.wellbeing.priv','nats.production.wellbeing.priv','pgread.production.wellbeing.priv','pgwrite.production.wellbeing.priv','otel.production.wellbeing.priv','thumbor.production.wellbeing.priv','temporal.au-1.production.wellbeing.priv']
for h in names:
    try: r=','.join(sorted(set(socket.gethostbyname_ex(h)[2])))
    except Exception as e: r='ERR:%s'%type(e).__name__
    print('DNS', h, r[:70])
print('END')
