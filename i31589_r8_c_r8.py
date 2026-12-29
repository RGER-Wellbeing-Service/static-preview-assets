#!/usr/bin/env python3
# i31589 r8: cleanup + write-power check on serverless redis + 11211 probes on all IPs
import socket, ssl, time, json, subprocess, random

def sh(c, t=15):
    try:
        return subprocess.run(c, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=t).stdout.decode('utf8', 'replace')
    except Exception as e:
        return 'ERR ' + repr(e)

def tls_call(ip, port, *args):
    s = socket.create_connection((ip, port), timeout=4)
    ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
    s = ctx.wrap_socket(s, server_hostname=ip); s.settimeout(6)
    out = b'*%d\r\n' % len(args)
    for a in args:
        if isinstance(a, str): a = a.encode()
        out += b'$%d\r\n%s\r\n' % (len(a), a)
    s.sendall(out); time.sleep(0.2)
    d = s.recv(800); s.close(); return d

rand = ''.join(random.choices('abcdef', k=6))
tk = 'i31589_writecheck:' + rand
print('WRITE_TEST SET', tls_call('10.32.161.226', 6379, 'SET', tk, 'yes', 'EX', '60'), flush=True)
print('WRITE_TEST GET', tls_call('10.32.161.226', 6379, 'GET', tk), flush=True)
print('WRITE_TEST DEL', tls_call('10.32.161.226', 6379, 'DEL', tk), flush=True)

# cleanup the r7 poison key (if still present)
P = '/unsafe/137x137/https://wellbeing-production.s3.eu-west-1.amazonaws.com/members/avatars/2026-12-23/04-30-43-329_826c0abf-8b5f-4f03-8c30-1de11373f748'
print('R7KEY EXISTS', tls_call('10.32.161.226', 6379, 'EXISTS', 'result:' + P), flush=True)

# 11211 on all 3
for ip in ['10.32.161.226', '10.32.177.27', '10.32.180.79']:
    try:
        s = socket.create_connection((ip, 11211), timeout=3); s.settimeout(2)
        s.sendall(b'stats\r\n')
        try: d = s.recv(200)
        except Exception as e: d = ('ERR ' + repr(e)).encode()
        print('MC', ip, repr(d[:80]), flush=True)
        s.close()
    except Exception as e:
        print('MC', ip, 'CONN', repr(e)[:80], flush=True)
