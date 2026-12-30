import socket, select, time
T=[('10.32.0.2',[53]),('10.32.169.237',[22,80]),('10.32.178.203',[80]),
   ('10.31.169.148',[7233,4222,8222,80,443]),('10.31.221.97',[7233,4222]),('10.31.242.36',[7233,4222]),
   ('10.31.0.2',[53]),('10.31.162.57',[22,80]),('10.31.11.174',[22,80,443]),('10.31.166.166',[22]),
   ('10.34.0.2',[53]),('10.34.11.174',[22,80,443]),('10.34.21.234',[22]),('10.34.166.166',[22]),
   ('10.3.24.18',[5044,443,80]),('10.3.14.50',[5044]),('10.3.34.242',[5044])]
t0=time.time(); pend=[]; out={}
for ip,ps in T:
    for p in ps:
        s=socket.socket(); s.setblocking(False)
        try: r=s.connect_ex((ip,p))
        except Exception as e: r=-3
        if r==0: out[(ip,p)]='OPEN'; s.close()
        elif r in (115,11): pend.append((s,ip,p))
        else: out[(ip,p)]='e%d'%r; s.close()
end=t0+3.0
while pend and time.time()<end:
    _,w,_=select.select([],[x[0] for x in pend],[],max(0,end-time.time()))
    for s in w:
        for i,(ss,ip,p) in enumerate(pend):
            if ss is s:
                e=s.getsockopt(socket.SOL_SOCKET, socket.SO_ERROR)
                out[(ip,p)]='OPEN' if e==0 else 'e%d'%e
                s.close(); pend.pop(i); break
for s,ip,p in pend: out[(ip,p)]='TIMEOUT'; s.close()
cur=None
for ip,ps in T:
    print('TCP', ip, ' '.join('%d:%s'%(p,out[(ip,p)]) for p in ps))
print('DUR', round(time.time()-t0,1), 'END')
