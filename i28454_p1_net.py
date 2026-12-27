import socket, subprocess, ssl, time
def sh(c, t=25):
    try: return subprocess.run(c, shell=True, capture_output=True, text=True, timeout=t).stdout.strip()
    except Exception as e: return 'ERR '+repr(e)[:60]
print('HOST', socket.gethostname())
print('RESOLV', open('/etc/resolv.conf').read().strip().replace('\n','|')[:200])
print('EGRESS', sh('curl -sS -m 8 https://checkip.amazonaws.com'))
hosts=['wazuh-dashboard.rewardgateway.net','cacti.production.aws.rewardgateway.net','wazuh-production-242a8977fea36b43.elb.eu-west-1.amazonaws.com','production.aws.rewardgateway.net','cacti.aws.rewardgateway.net','wazuh-manager','wazuh','cacti']
for h in hosts:
    try:
        ips=sorted(set(x[4][0] for x in socket.getaddrinfo(h,None)))
        print('DNS',h,ips)
    except Exception as e:
        print('DNSERR',h,type(e).__name__,str(e)[:40])
ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
for h in ['wazuh-dashboard.rewardgateway.net','cacti.production.aws.rewardgateway.net']:
    for url in ['https://'+h+'/', 'http://'+h+'/']:
        t0=time.time()
        try:
            s=socket.create_connection((h,443 if url.startswith('https') else 80),timeout=8)
            if url.startswith('https'): s=ctx.wrap_socket(s,server_hostname=h)
            s.settimeout(10)
            s.sendall(('GET / HTTP/1.1\r\nHost: %s\r\nConnection: close\r\n\r\n'%h).encode())
            d=s.recv(400)
            print('HTTP',url,'%d B %.1fs'%(len(d),time.time()-t0),repr(d[:160]))
        except Exception as e:
            print('HTTPERR',url,type(e).__name__,str(e)[:60],'%.1fs'%(time.time()-t0))
