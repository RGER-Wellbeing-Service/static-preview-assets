import socket, subprocess
def sh(c):
    try: return subprocess.check_output(c, shell=True, stderr=subprocess.STDOUT, timeout=5).decode('utf8','replace').strip().replace('\n','|')
    except Exception as e: return 'ERR:%s'%str(e)[:60]
print('HOST', socket.gethostname().strip(), 'uid', sh('id -u'))
for t in ['10.31.169.148','10.31.0.2','10.34.11.174','10.34.0.2','10.3.24.18','10.32.0.2']:
    print('RT', t, sh('ip route get %s'%t)[:110])
print('HOSTS', open('/etc/hosts').read().replace('\n','|')[:260])
names=['thirdparty-internal-nlb-aa88974c7f98e2cf.elb.eu-west-1.amazonaws.com','temporal.staging.wellbeing.priv','temporal.au-1.testing.wellbeing.priv','nats-service.staging.wellbeing.priv','worker0.production.wellbeing.priv','app.production.wellbeing.priv','logstash.testing.management.rg-cdn.net','rg-internal-nlb-aa7b3431a4904078.elb.eu-west-1.amazonaws.com','pgread.au-1.bminus.rewardgateway.net','thumbor.staging.wellbeing.priv']
for h in names:
    try: r=','.join(sorted(set(socket.gethostbyname_ex(h)[2])))
    except Exception as e: r='ERR:%s'%type(e).__name__
    print('DNS', h[:70], r[:90])
print('END')
