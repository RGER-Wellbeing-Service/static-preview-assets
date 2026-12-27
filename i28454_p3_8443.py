import socket, ssl, time, hashlib
host='54.155.255.155'
ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
def probe_tls(port, raw, label, sni='wazuh-dashboard.rewardgateway.net'):
    t0=time.time()
    try:
        s=socket.create_connection((host,port),timeout=8)
        ss=ctx.wrap_socket(s,server_hostname=sni)
        der=ss.getpeercert(binary_form=True)
        print(label,'tls',ss.version(),'cert',hashlib.sha256(der).hexdigest()[:10],'%.1fs'%(time.time()-t0))
        ss.settimeout(12); ss.sendall(raw)
        d=b''
        try:
            while len(d)<600:
                x=ss.recv(600)
                if not x: break
                d+=x
        except Exception as e: d+=('[%s]'%type(e).__name__).encode()
        print(label,'resp',len(d),'%.1fs'%(time.time()-t0),repr(d[:200]))
        ss.close()
    except Exception as e:
        print(label,'ERR',type(e).__name__,str(e)[:80],'%.1fs'%(time.time()-t0))
raw=b'GET / HTTP/1.1\r\nHost: wazuh-dashboard.rewardgateway.net\r\nConnection: close\r\n\r\n'
probe_tls(8443, raw, '8443-tls')
# plain http on 8443
try:
    t0=time.time(); s=socket.create_connection((host,8443),timeout=8); s.settimeout(10)
    s.sendall(raw); d=s.recv(200); print('8443-plain',len(d),'%.1fs'%(time.time()-t0),repr(d[:100]))
except Exception as e: print('8443-plain ERR',type(e).__name__,str(e)[:60])
# POST on 443
probe_tls(443, b'POST /api/status HTTP/1.1\r\nHost: wazuh-dashboard.rewardgateway.net\r\nContent-Length: 0\r\nConnection: close\r\n\r\n', '443-post')
