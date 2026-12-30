import socket, time, select, shutil
print('WHICH', shutil.which('traceroute'), shutil.which('tracepath'), shutil.which('ping'))
def icmp_hops(ip, port, maxh=6, tmo=0.9):
    try:
        rs=socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_ICMP); rs.setblocking(False)
    except Exception as e: return 'RAWERR:%s'%str(e)[:40]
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
            ihl=(d[0]&0xf)*4
            if len(d)<ihl+28: continue
            emb=d[ihl+8:ihl+8+20]
            if socket.inet_ntoa(emb[16:20])!=ip: continue
            typ=d[ihl]; code=d[ihl+1]; src=socket.inet_ntoa(d[12:16])
            if typ==11: got=('TE',src); break
            if typ==3: got=('UN%d'%code,src); break
        s.close()
        hops.append('%d:%s'%(ttl, got[1] if got else ('OK' if r==0 else '-')))
        if r==0: break
    rs.close(); return ' '.join(hops)
for ip,port in [('10.32.171.75',80),('10.31.169.148',7233),('10.34.11.174',22)]:
    print('TR', ip, port, icmp_hops(ip,port))
import subprocess
for ip in ['10.31.169.148','10.31.11.174','10.34.11.174','10.32.171.75']:
    try: print('PING', ip, subprocess.check_output('ping -c1 -W2 -n '+ip, shell=True, stderr=subprocess.STDOUT, timeout=6).decode('utf8','replace').replace('\n','|')[:160])
    except Exception as e: print('PING', ip, 'ERR', str(e)[:60])
print('END')
