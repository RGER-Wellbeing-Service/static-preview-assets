#!/usr/bin/env python3
import socket, ssl, time, subprocess

def tcp(ip, port, t=5):
    s=socket.socket(); s.settimeout(t)
    st=time.time()
    try:
        s.connect((ip,port)); dt=time.time()-st; s.close(); return "OPEN %.2fs"%dt
    except Exception as e:
        return "FAIL %s: %s"%(type(e).__name__, str(e)[:60])

def http_raw(ip, port, host, path="/", tls=False, sni=None, method="GET", extra="", timeout=8):
    try:
        s=socket.create_connection((ip,port),timeout=timeout)
        if tls:
            ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
            s=ctx.wrap_socket(s, server_hostname=sni or host)
        req=(method+" "+path+" HTTP/1.1\r\nHost: "+host+"\r\nUser-Agent: Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36\r\nAccept: */*\r\nConnection: close\r\n"+extra+"\r\n").encode()
        s.sendall(req); s.settimeout(timeout)
        data=b""
        while len(data)<20000:
            try: d=s.recv(8192)
            except socket.timeout: break
            if not d: break
            data+=d
        s.close()
        head=data.split(b"\r\n\r\n",1)[0].decode('latin1','replace')
        body=data.split(b"\r\n\r\n",1)[1] if b"\r\n\r\n" in data else b""
        return "st=%s len=%d | %s | body=%r"%(head.split('\r\n')[0] if head else '', len(data), head.replace('\r\n',' || ')[:300], body[:150])
    except Exception as e:
        return "ERR %s: %s"%(type(e).__name__, str(e)[:80])

def tls_info(ip, port, sni, timeout=6):
    try:
        s=socket.create_connection((ip,port),timeout=timeout)
        ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
        ss=ctx.wrap_socket(s, server_hostname=sni)
        cert=ss.getpeercert()
        subj=cert.get('subject'); iss=cert.get('issuer'); san=cert.get('subjectAltName')
        v=ss.version(); c=ss.cipher()
        ss.close()
        return "TLS_OK %s %s subj=%s iss=%s san=%s"%(v, c, subj, iss, san)
    except Exception as e:
        return "TLS_ERR %s: %s"%(type(e).__name__, str(e)[:120])

def P(*a): print(*a, flush=True)

IP="173.61.78.92"
P("== step1: 173.61.78.92 ports ==")
for p in (80,443,8001,8080,8443,8158,21,22):
    P("port",p,tcp(IP,p,4))
P("-- http 80 root --")
P("hostip:", http_raw(IP,80,IP,"/"))
P("hostwbiprod:", http_raw(IP,80,"wbiprod.storedvalue.com","/"))
P("hostportal:", http_raw(IP,80,"portal.storedvalue.com","/"))
P("hostlocalhost:", http_raw(IP,80,"localhost","/"))
P("-- https 443 --")
P("tls:", tls_info(IP,443,"173.61.78.92"))
P("tls wbiprod:", tls_info(IP,443,"wbiprod.storedvalue.com"))
P("https root snihost:", http_raw(IP,443,"wbiprod.storedvalue.com","/",tls=True))
P("https clientInfo:", http_raw(IP,443,"wbiprod.storedvalue.com","/wbir/api/clientInfo/currys",tls=True))
P("https oltp-gift:", http_raw(IP,443,"svc.storedvalue.com","/oltp-gift/authenticate/",tls=True,method="POST"))
P("https wizard:", http_raw(IP,443,"sftp.storedvalue.com","/goanywhere/wizard/InitialAccountSetup.xhtml",tls=True))
P("https portal path:", http_raw(IP,443,"portal.storedvalue.com","/",tls=True))
P("plain-http-on-443:", http_raw(IP,443,"wbiprod.storedvalue.com","/"))

P("")
P("== step2: portal.storedvalue.com ==")
try: P("dns:", socket.getaddrinfo("portal.storedvalue.com",None,proto=socket.IPPROTO_TCP)[:3])
except Exception as e: P("dns err", e)
for p in (80,443,8080,8443):
    P("port",p,tcp("65.82.130.73",p,5))
P("http80 root:", http_raw("65.82.130.73",80,"portal.storedvalue.com","/"))
P("tls443:", tls_info("65.82.130.73",443,"portal.storedvalue.com",8))
P("https root:", http_raw("65.82.130.73",443,"portal.storedvalue.com","/",tls=True))
P("https goanywhere:", http_raw("65.82.130.73",443,"portal.storedvalue.com","/goanywhere/",tls=True))
P("https wizard:", http_raw("65.82.130.73",443,"portal.storedvalue.com","/goanywhere/wizard/InitialAccountSetup.xhtml",tls=True))
# legacy TLS attempts via openssl
for opt in [["-tls1_2"],["-tls1_1"],["-tls1"],["-tls1_2","-cipher","DEFAULT@SECLEVEL=0"],["-tls1_2","-cipher","ALL:@SECLEVEL=0"]]:
    try:
        r=subprocess.run(["timeout","8","openssl","s_client","-connect","65.82.130.73:443","-servername","portal.storedvalue.com","-brief"]+opt, input=b"", capture_output=True, timeout=12)
        txt=(r.stdout+r.stderr).decode('latin1','replace').replace('\n',' | ')[:300]
        P("openssl", opt, "->", txt)
    except Exception as e:
        P("openssl", opts if False else opt, "ERR", type(e).__name__, str(e)[:100])

P("")
P("== step3: sftp baseline from container ==")
P("tcp:", tcp("65.82.130.38",443,5))
P("sftp root:", http_raw("65.82.130.38",443,"sftp.storedvalue.com","/",tls=True))
P("sftp wizard:", http_raw("65.82.130.38",443,"sftp.storedvalue.com","/goanywhere/wizard/InitialAccountSetup.xhtml",tls=True))
P("sftp wbiprod-clientInfo:", http_raw("65.82.130.38",443,"sftp.storedvalue.com","/webclient/Login.xhtml",tls=True))
