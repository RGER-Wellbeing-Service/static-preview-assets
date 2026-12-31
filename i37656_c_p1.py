import socket, ssl, json, sys

IP='52.5.220.237'
HOSTS=['svs','token-service-backend','mailhog','rabbit','lzbackend','landingzone-hasura','qualtrics-be','rgportal-be','shortybackend','report-manager','recipe-order-processor','openloop','nazenden']
PORTS=[80,443,8443]
CTX=ssl.create_default_context(); CTX.check_hostname=False; CTX.verify_mode=ssl.CERT_NONE

def probe(host, port):
    out={'host':host,'port':port}
    try:
        s=socket.create_connection((IP,port),timeout=15)
    except Exception as e:
        out['conn']='ERR '+repr(e)[:120]; return out
    try:
        if port in (443,8443):
            ss=CTX.wrap_socket(s, server_hostname=host)
            out['tls']=ss.version() or ''
            s=ss
        req=('GET / HTTP/1.1\r\nHost: %s.sandbox-bastion.tangocard.com\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\nConnection: close\r\n\r\n' % host)
        s.sendall(req.encode())
        s.settimeout(20)
        data=b''
        while len(data)<3000:
            try:
                d=s.recv(4096)
            except socket.timeout:
                out['timeout']=True; break
            if not d: break
            data+=d
        out['len']=len(data)
        out['raw']=data[:600].decode('utf8','replace')
    except Exception as e:
        out['err']=repr(e)[:150]
    try: s.close()
    except: pass
    return out

res=[]
for h in HOSTS:
    for p in PORTS:
        r=probe(h,p)
        res.append(r)
        print(json.dumps(r)[:700])

blob=json.dumps(res)
print('TOTAL',len(blob))
