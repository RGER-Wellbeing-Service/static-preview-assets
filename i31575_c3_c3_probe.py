#!/usr/bin/env python3
import socket, ssl, subprocess

def P(*a): print(*a, flush=True)

def sh(cmd, t=20):
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, timeout=t)
        return (r.stdout + r.stderr).decode('utf8','replace')
    except Exception as e:
        return "EXECERR %r" % (e,)

IP="10.42.30.159"
P("== route ==")
P(sh("ip route get %s 2>&1 | head -3; cat /proc/net/route | head -8" % IP)[:500])

def curl(url, extra="", t=8):
    c = ("curl -sS -v --max-time %d --connect-timeout 3 -o /tmp/bout "
         "-w 'HTTP=%%{http_code} ip=%%{remote_ip} tc=%%{time_connect} sz=%%{size_download}' %s %s") % (t, extra, url)
    out = sh(c, t=t+8)
    body = sh("head -c 200 /tmp/bout | tr '\\n' ' '", t=5).strip()
    # keep only key lines
    lines = [l for l in out.splitlines() if any(k in l for k in ('* ', '< ', 'HTTP=', 'curl:', 'Curl error'))]
    return " || ".join(lines)[:700] + " | BODY=" + body[:200]

P("== curl http 80 ==")
P("A nohost:", curl("http://%s/" % IP))
P("B host-img:", curl("http://%s/" % IP, "-H 'Host: img.engagement.rewardgateway.com'"))
P("C h10:", curl("http://%s/" % IP, "--http1.0 -H 'Host: img.engagement.rewardgateway.com'"))

P("== curl https 443 ==")
P("D resolve-hdr:", curl("https://img.engagement.rewardgateway.com/", "-k --resolve img.engagement.rewardgateway.com:443:%s" % IP))
P("E ip-sni:", curl("https://%s/" % IP, "-k"))
P("F ip-sni-host:", curl("https://%s/" % IP, "-k -H 'Host: img.engagement.rewardgateway.com'"))

P("== curl https 8443 ==")
P("G 8443:", curl("https://%s:8443/" % IP, "-k"))
P("H 8443 host:", curl("https://img.engagement.rewardgateway.com:8443/", "-k --resolve img.engagement.rewardgateway.com:8443:%s" % IP))

P("== raw socket timing 80 ==")
try:
    t0=__import__('time').time()
    s=socket.create_connection((IP,80),timeout=3)
    P("connect ok %.3fs"%(time.time()-t0))
    s.sendall(b"GET / HTTP/1.1\r\nHost: img.engagement.rewardgateway.com\r\nConnection: close\r\n\r\n")
    s.settimeout(5)
    try:
        d=s.recv(200); P("recv:", repr(d[:150]))
    except socket.timeout: P("recv: TIMEOUT")
    try:
        d=s.recv(200); P("recv2:", repr(d[:100]))
    except Exception as e: P("recv2:", repr(e)[:80])
    s.close()
except Exception as e:
    P("raw err", repr(e)[:120])
