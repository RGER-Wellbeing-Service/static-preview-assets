#!/usr/bin/env python3
# i31589 r5: inspect tc_redis result storage implementation + existing value format + local HTTP entrypoint
import os, subprocess, json, socket, sys, time

def sh(c, t=20):
    try:
        return subprocess.run(c, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=t).stdout.decode('utf8', 'replace')
    except Exception as e:
        return 'ERR ' + repr(e)

print('== tc_redis files ==', flush=True)
print(sh("find / -path '*tc_redis*' -name '*.py' 2>/dev/null | head -10").strip()[:500], flush=True)
print('== tc_redis result_storage source ==', flush=True)
print(sh("for f in $(find / -path '*tc_redis*' -name '*.py' 2>/dev/null | head -4); do echo FILE:$f; sed -n 1,160p $f; done").replace('\n\n', '\n')[:4500], flush=True)

print('== local redis value sample ==', flush=True)
import re
def rd(s, n=20000):
    return s.recv(n)
try:
    s = socket.create_connection(('172.16.1.46', 6379), timeout=4); s.settimeout(5)
    k = '/unsafe/50x50/https://assets.wb.rewardgateway.com/members/avatars/2025-06-09/19-04-18-543_ecd7232b-ca65-4023-9b28-a0f903d14d2e'
    s.sendall(('TYPE result:%s\r\n' % k).encode()); time.sleep(0.2); print('TYPE->', repr(s.recv(200)[:80]), flush=True)
    s.sendall(('STRLEN result:%s\r\n' % k).encode()); time.sleep(0.2); print('STRLEN->', repr(s.recv(200)[:80]), flush=True)
    s.sendall(('GET result:%s\r\n' % k).encode()); time.sleep(0.5)
    d = s.recv(20000)
    print('GET_HEAD', repr(d[:120]), '...len', len(d), flush=True)
    # find first binary bytes after header
    idx = d.find(b'\r\n', d.find(b'\r\n') + 2)
    print('BODY_START', repr(d[idx+2:idx+60]) if idx > 0 else '', flush=True)
    s.close()
except Exception as e:
    print('REDIS_ERR', repr(e), flush=True)

print('== listeners ==', flush=True)
print(sh("ss -ltnp 2>/dev/null | grep -E ':80 |:443 |:8888|python|nginx' | head -15").strip()[:800], flush=True)
print('== local http ==', flush=True)
print(sh("curl -sS -m 5 -o /dev/null -w 'h1=%{http_code} ' http://127.0.0.1/healthcheck; curl -sk -m 5 -o /dev/null -w 'h2=%{http_code} ' https://127.0.0.1/healthcheck; echo").strip()[:300], flush=True)
print(sh("curl -sS -m 5 http://127.0.0.1/healthcheck | head -c 100; echo; cat /etc/nginx/conf.d/*.conf 2>/dev/null | head -60").strip()[:1500], flush=True)
