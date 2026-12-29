#!/usr/bin/env python3
import socket, subprocess, sys, os, json

HOSTS = ['10.32.171.75', '10.32.177.66', '10.32.162.18']

def sh(c):
    try:
        p = subprocess.run(c, shell=True, capture_output=True, timeout=10)
        return (p.stdout + p.stderr).decode('utf8', 'replace').strip()
    except Exception as e:
        return 'ERR ' + repr(e)[:100]

print('WHOAMI', sh('id; hostname; cat /etc/os-release | head -2'))
print('SSH', sh('which ssh sshpass sshd ssh-keygen; ssh -V 2>&1'))
print('PY', sh('python3 -V; python3 -c "import paramiko; print(\"PDK\", paramiko.__version__)" 2>&1'))
print('PIPLIST', sh('python3 -m pip list 2>/dev/null | grep -i -E "paramiko|fabric|cryptography|ssh" | head -5'))
print('ENV', sh('env | sort | head -40'))
print('HOMEFILES', sh('ls -la /root /home 2>/dev/null; ls -la /app 2>/dev/null | head -20'))
print('SSHKEYS', sh('ls -la /root/.ssh /home/*/.ssh 2>/dev/null'))
print('NET', sh('cat /proc/net/route | head; hostname -i 2>/dev/null'))

for h in HOSTS:
    for port in (22,):
        s = socket.socket()
        s.settimeout(4)
        try:
            s.connect((h, port))
            s.settimeout(3)
            b = s.recv(256)
            print('PORT', h, port, 'OPEN', repr(b[:120]))
        except Exception as e:
            print('PORT', h, port, 'ERR', repr(e)[:80])
        finally:
            s.close()
