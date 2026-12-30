import socket, subprocess
socket.setdefaulttimeout(2)
def res(h):
    try: return ','.join(sorted(set(socket.gethostbyname_ex(h)[2])))
    except Exception as e: return 'ERR:%s' % type(e).__name__
for h in ['thirdparty-internal-nlb-aa88974c7f98e2cf.elb.eu-west-1.amazonaws.com','logstash.testing.management.rg-cdn.net','worker0.production.wellbeing.priv','thumbor.wb.rewardgateway.com','app.production.wellbeing.priv','nats.production.movespring.priv','manager0.production.movespring.priv','rg-internal-nlb-aa7b3431a4904078.elb.eu-west-1.amazonaws.com']:
    print('DNS', h, res(h))
def tcp(ip, ports, tmo=0.9):
    out=[]
    for p in ports:
        s=socket.socket(); s.settimeout(tmo)
        try: r=s.connect_ex((ip,p)); out.append('%d:%s'%(p,'OPEN' if r==0 else r))
        except Exception as e: out.append('%d:EX'%p)
        s.close()
    return ' '.join(out)
for ip,ps in [('10.31.169.148',[7233,4222,80,443]),('10.31.221.97',[7233,4222]),('10.31.242.36',[7233]),('10.31.162.57',[22,80]),('10.31.21.234',[22]),('10.34.11.174',[22,80,443]),('10.34.166.166',[22]),('10.3.24.18',[5044,443]),('10.1.100.189',[443]),('10.0.1.45',[4222]),('10.1.0.18',[5432]),('10.32.171.75',[2377]),('10.32.178.203',[80])]:
    print('TCP', ip, tcp(ip,ps))
print('END')
