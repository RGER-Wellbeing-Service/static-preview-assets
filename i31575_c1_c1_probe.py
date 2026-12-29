#!/usr/bin/env python3
import socket, ssl, time, subprocess

def P(*a): print(*a, flush=True)

P("== env ==")
for c in ["id", "hostname", "hostname -I 2>/dev/null || ip -4 addr 2>/dev/null | grep inet", "cat /etc/hostname", "cat /etc/resolv.conf"]:
    try:
        out = subprocess.run(c, shell=True, capture_output=True, timeout=8)
        P("$", c, "=>", out.stdout.decode('utf8','replace').strip()[:300].replace('\n',' | '))
    except Exception as e:
        P("$", c, "ERR", repr(e)[:100])

IP="10.42.30.159"
P("== tcp ports on", IP, "==")
ports=[80,443,8080,8443,8000,8001,8888,3000,5000,9000,22,21,25,587,465,110,143,993,995,3306,5432,6379]
for p in ports:
    s=socket.socket(); s.settimeout(3); st=time.time()
    try:
        s.connect((IP,p)); s.close(); P("port", p, "OPEN %.2fs"%(time.time()-st))
    except Exception as e:
        P("port", p, "FAIL", type(e).__name__, str(e)[:50])
    finally:
        try: s.close()
        except: pass

def http_raw(ip,port,host,path="/",tls=False,sni=None,timeout=8,maxb=20000):
    try:
        s=socket.create_connection((ip,port),timeout=timeout)
        if tls:
            ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
            s=ctx.wrap_socket(s, server_hostname=sni or host)
        req="GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0 (X11; Linux x86_64) Chrome/120\r\nAccept: */*\r\nConnection: close\r\n\r\n"%(path,host)
        s.sendall(req.encode()); s.settimeout(timeout)
        data=b""
        while len(data)<maxb:
            try: d=s.recv(8192)
            except socket.timeout: break
            if not d: break
            data+=d
        s.close()
        return data
    except Exception as e:
        return ("ERR %s: %s"%(type(e).__name__,str(e)[:120])).encode()

def show(tag, data):
    if isinstance(data, bytes) and data.startswith(b"ERR "):
        P(tag, data.decode('latin1')[:200]); return
    head=data.split(b"\r\n\r\n",1)[0].decode('latin1','replace')
    body=data.split(b"\r\n\r\n",1)[1] if b"\r\n\r\n" in data else b""
    P(tag, "len=%d"%(len(data)), "|", head.replace('\r\n',' || ')[:420], "|| BODY:", repr(body[:120]))

P("== 80 vhosts ==")
for h in ["img.engagement.rewardgateway.com","engagement.rewardgateway.com","rewardgateway.com","localhost","10.42.30.159"]:
    show("H:"+h, http_raw(IP,80,h,"/"))
P("== 443 tls ==")
show("TLS img.engagement", http_raw(IP,443,"img.engagement.rewardgateway.com","/",tls=True,sni="img.engagement.rewardgateway.com"))
