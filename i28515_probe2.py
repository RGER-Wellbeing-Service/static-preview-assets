import socket, time
IPS = ['99.80.128.53','54.217.76.223','63.34.53.176','52.17.221.47','52.208.65.58','40.180.114.34','34.254.132.88','52.48.181.123','40.180.11.140']
PORTS = [443, 80, 8088, 8443, 8000, 8888, 5000, 3000]
out=[]
for ip in IPS:
    line=[]
    for p in PORTS:
        s=socket.socket(socket.AF_INET, socket.SOCK_STREAM); s.settimeout(4)
        t0=time.time()
        try:
            s.connect((ip,p)); r='OPEN(%.1f)'%(time.time()-t0)
        except socket.timeout: r='TIMEOUT'
        except Exception as e: r='ERR:'+type(e).__name__
        s.close()
        line.append('%d:%s'%(p,r))
    out.append('%s %s' % (ip, ' '.join(line)))
# IPv6 check
for h in ['rgsuperset.production.core.rg-cdn.net','rg-reporting.production.core.rg-cdn.net']:
    try: out.append('AAAA %s: %s' % (h, socket.getaddrinfo(h,443,socket.AF_INET6)))
    except Exception as e: out.append('AAAA %s: ERR %s' % (h, repr(e)[:60]))
print('\n'.join(out)[:11500])
