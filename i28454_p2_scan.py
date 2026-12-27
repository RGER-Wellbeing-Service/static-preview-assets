import socket, ssl, time
host='54.155.255.155'
ports=[21,22,25,53,80,443,3000,3306,3389,5432,5601,6379,8000,8080,8443,8888,9200,9300,1514,1515,514,55000,10000,1516,1517]
openp=[]
for p in ports:
    s=socket.socket(); s.settimeout(2)
    try:
        if s.connect_ex((host,p))==0: openp.append(p)
    except Exception: pass
    s.close()
print('OPEN',openp)
ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
# SNI variant certs
for sni in ['wazuh-dashboard.rewardgateway.net','zzz-random.example.com',None]:
    try:
        s=socket.create_connection((host,443),timeout=8)
        ss=ctx.wrap_socket(s,server_hostname=sni)
        der=ss.getpeercert(binary_form=True)
        import hashlib
        cn=[x for x in ss.getpeercert().get('subject',()) if x[0]=='commonName'] if ss.getpeercert() else None
        print('SNI',sni,'cert_sha',hashlib.sha256(der).hexdigest()[:12],'len',len(der))
        ss.close()
    except Exception as e:
        print('SNI',sni,'ERR',type(e).__name__,str(e)[:60])
# plain http
try:
    t0=time.time(); s=socket.create_connection((host,80),timeout=8); s.settimeout(12)
    s.sendall(b'GET / HTTP/1.1\r\nHost: wazuh-dashboard.rewardgateway.net\r\nConnection: close\r\n\r\n')
    d=s.recv(500); print('HTTP80',len(d),'%.1fs'%(time.time()-t0),repr(d[:150]))
except Exception as e: print('HTTP80 ERR',type(e).__name__,str(e)[:60])
# 443 after tls: measure read/write behavior & maybe send partial then more
try:
    s=socket.create_connection((host,443),timeout=8)
    ss=ctx.wrap_socket(s,server_hostname='wazuh-dashboard.rewardgateway.net'); ss.settimeout(15)
    t0=time.time(); ss.sendall(b'GET / HTTP/1.1\r\nHost: wazuh-dashboard.rewardgateway.net\r\nConnection: close\r\n\r\n')
    try:
        d=ss.recv(100); print('443 recv',len(d),'%.1fs'%(time.time()-t0),repr(d))
    except Exception as e: print('443 recv err',type(e).__name__,'%.1fs'%(time.time()-t0))
except Exception as e: print('443 ERR',e)
