#!/usr/bin/env python3
import socket, ssl, time

def P(*a): print(*a, flush=True)

def tcp(ip, port, t=2.0):
    s=socket.socket(); s.settimeout(t); st=time.time()
    try:
        s.connect((ip,port)); dt=time.time()-st; s.close(); return "OPEN %.4f"%dt
    except Exception as e:
        return "FAIL %s" % type(e).__name__
    finally:
        try: s.close()
        except: pass

targets = ["10.42.30.1","10.42.30.2","10.42.30.100","10.42.30.158","10.42.30.159","10.42.30.160","10.42.30.200","10.42.30.250",
           "10.42.31.1","10.42.29.1","10.42.0.1","10.41.1.1","10.32.0.1"]
P("== neighbor tcp matrix :80/:443/:8443 ==")
for ip in targets:
    r80=tcp(ip,80); r443=tcp(ip,443); r8443=tcp(ip,8443)
    P(ip, "80:"+r80, "443:"+r443, "8443:"+r8443)

P("== reverse dns ==")
try:
    P(socket.gethostbyaddr("10.42.30.159"))
except Exception as e:
    P("ptr err", type(e).__name__, str(e)[:80])

def http(ip, port, host, t=4):
    try:
        s=socket.create_connection((ip,port),timeout=2)
        s.sendall(("GET / HTTP/1.0\r\nHost: %s\r\n\r\n"%host).encode())
        s.settimeout(t)
        d=b""
        try:
            while len(d)<2000:
                x=s.recv(1024)
                if not x: break
                d+=x
        except socket.timeout: pass
        s.close()
        return "len=%d %r"%(len(d), d[:200])
    except Exception as e:
        return "ERR %r"%(e,)[:80]

P("== neighbors http 80 (Host img.engagement.rewardgateway.com) ==")
for ip in ["10.42.30.1","10.42.30.2","10.42.30.100","10.42.30.158","10.42.30.160","10.42.30.200","10.42.31.1"]:
    P(ip, http(ip,80,"img.engagement.rewardgateway.com"))

P("== SNI variants on 10.42.30.159:443 ==")
def tls(ip, port, sni, t=4):
    try:
        s=socket.create_connection((ip,port),timeout=2)
        ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
        s.settimeout(t); st=time.time()
        ss=ctx.wrap_socket(s, server_hostname=sni)
        dt=time.time()-st
        try: cert=ss.getpeercert()
        except: cert=None
        v=ss.version(); ss.close()
        return "TLSOK %.2fs v=%s cert=%s"%(dt,v,str(cert)[:200])
    except Exception as e:
        return "TLSERR %s %s"% (type(e).__name__, str(e)[:80])

for sni in ["img.mailin.fr","mailin.fr","engagement.rewardgateway.com","sib.sibautomation.com","10.42.30.159"]:
    P("443 sni=%s:"%sni, tls("10.42.30.159",443,sni))
    P("8443 sni=%s:"%sni, tls("10.42.30.159",8443,sni))
