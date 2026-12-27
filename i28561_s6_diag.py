import socket, subprocess, os

def sh(c, t=40):
    try:
        return subprocess.run(c, shell=True, capture_output=True, text=True, timeout=t).stdout
    except Exception as e:
        return 'ERR ' + str(e)[:60]

SQN = 'rg.aws.production.wellbeing.squid.error'
print('HOSTNAME', socket.gethostname())
print('RESOLV', open('/etc/resolv.conf').read().replace('\n', ' | ')[:200])
print('HOSTS', open('/etc/hosts').read().replace('\n', ' | ')[:260])
try:
    print('GHBN', SQN, socket.gethostbyname_ex(SQN))
except Exception as e:
    print('GHBN ERR', str(e)[:80])
print('GETENT', sh('getent hosts ' + SQN)[:200])
print('NSLOOKUP', sh('nslookup %s 2>&1' % SQN)[:300])
for f in ['fqdncache', 'ipcache']:
    p = '/tmp/mgr/' + f
    if os.path.exists(p):
        d = open(p, 'rb').read()
        print('FILE', f, len(d))
        lines = d.decode('utf8', 'replace').split('\n')
        hits = [l.strip() for l in lines if 'squid' in l.lower() or SQN in l]
        print('SQHITS', f, len(hits), hits[:4])
        h32 = [l.strip() for l in lines if '10.32.' in l]
        print('CNT10.32', f, len(h32), h32[:4])
        for kw in ['storedvalue', 'xoxoday', 'tango', '3.250.243.117', 'svs']:
            hh = [l.strip() for l in lines if kw in l.lower()]
            print('KW', f, kw, len(hh), hh[:2])
    else:
        print('NOFILE', f)
print('LSMGR', sh('ls -la /tmp/mgr | head -45')[:1400])
print('DONE')
