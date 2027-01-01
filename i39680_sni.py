import socket, ssl, hashlib
IP="65.82.130.113"
def conn(sni, host, path="/", extra=None, timeout=4):
    try:
        s=socket.create_connection((IP,443),timeout=timeout); s.settimeout(4)
        c=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); c.check_hostname=False; c.verify_mode=ssl.CERT_NONE
        if sni:
            ss=c.wrap_socket(s,server_hostname=sni)
        else:
            ss=c.wrap_socket(s)
        der=ss.getpeercert(True)
        cert=ss.getpeercert()
        subj = cert and dict((k, v) for x in cert.get('subject',[]) for k,v in [x[0] if isinstance(x[0],tuple) else (x[0][0], x[0][1])]) if False else str(cert)[:160]
        req=b"GET "+path.encode()+b" HTTP/1.1\r\nHost: "+host.encode()+b"\r\nUser-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64)\r\nAccept: */*\r\nConnection: close\r\n"
        if extra:
            for k,v in extra.items(): req+=k.encode()+b": "+v.encode()+b"\r\n"
        req+=b"\r\n"
        ss.sendall(req)
        data=b""
        while len(data) < 600:
            try:
                d=ss.recv(600)
                if not d: break
                data+=d
            except socket.timeout: break
        print("sni=%-22s host=%-22s -> TLS=%s cert=%s len=%d | %s" % (repr(sni), host, ss.version(), hashlib.sha256(der).hexdigest()[:16], len(der), repr(data[:180])), flush=True)
        ss.close()
    except Exception as e:
        print("sni=%-22s host=%-22s -> ERR %s" % (repr(sni), host, repr(e)[:100]), flush=True)

for sni in ["crt.svspass.com","dev.svspass.com","qa.svspass.com","www.svspass.com","svspass.com",""]:
    conn(sni, sni or "svspass.com")
print("--- host header cross (sni=www) ---")
for host in ["crt.svspass.com","dev.svspass.com","qa.svspass.com","svspass.com"]:
    conn("www.svspass.com", host)
print("--- host cross (sni=crt) ---")
for host in ["www.svspass.com","svspass.com"]:
    conn("crt.svspass.com", host)
print("--- special headers (sni=www, host=www) ---")
conn("www.svspass.com","www.svspass.com","/",{"X-Forwarded-Host":"crt.svspass.com","X-Original-URL":"/","X-Rewrite-URL":"/"})
conn("www.svspass.com","crt.svspass.com","/",{"X-Forwarded-Host":"crt.svspass.com","X-Forwarded-Server":"crt.svspass.com"})
print("DONE")
