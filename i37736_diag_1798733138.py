import socket, ssl, subprocess, time, os

def sh(c):
    try:
        return subprocess.check_output(c, shell=True, stderr=subprocess.STDOUT, timeout=15).decode('utf8', 'replace').strip().replace('\n', ' ~ ')[:600]
    except Exception as e:
        return 'ERR:%r' % (e,)

print('R|iptnat=', sh('iptables -t nat -S 2>&1 | head -30'))
print('R|iptfilt=', sh('iptables -S 2>&1 | head -30'))
print('R|nft=', sh('nft list ruleset 2>&1 | head -20'))
print('R|env=', sh('env | grep -i -E "proxy|http" | head'))
print('R|envfile=', sh('cat /etc/environment 2>&1; cat /etc/profile.d/*proxy* 2>&1 | head -5'))
print('R|resolv=', sh('cat /etc/resolv.conf | head -6'))
print('R|route=', sh('ip route 2>&1 | head -6'))
print('R|netstat=', sh('cat /proc/net/tcp | wc -l'))

TARGETS = [('50.18.3.154', 443, 'argoP'), ('52.5.220.237', 443, 'svs'),
           ('104.20.23.154', 443, 'excom'), ('140.82.112.4', 443, 'gh'),
           ('1.1.1.1', 443, 'cf'), ('203.0.113.1', 443, 'TESTNET'),
           ('10.255.255.1', 443, 'priv'), ('50.18.3.154', 80, 'argoP80'),
           ('52.5.220.237', 8443, 'svs8443'), ('50.18.3.154', 22, 'argoP22')]
for ip, port, nm in TARGETS:
    t = time.time()
    try:
        s = socket.create_connection((ip, port), timeout=3)
        dt = time.time() - t
        print('T|%s|%s:%d|OK|%.2fs' % (nm, ip, port, dt))
        s.close()
    except Exception as e:
        print('T|%s|%s:%d|ERR|%.2fs|%s' % (nm, ip, port, time.time() - t, type(e).__name__))
print('END')