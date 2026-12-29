#!/usr/bin/env python3
import socket, ssl, subprocess, time

def P(*a): print(*a, flush=True)

def sh(cmd, t=20):
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, timeout=t)
        return (r.stdout + r.stderr).decode('utf8','replace')
    except Exception as e:
        return "EXECERR %r" % (e,)

IP="10.42.30.159"
P("== dns ==")
P(sh("getent hosts img.engagement.rewardgateway.com engagement.rewardgateway.com || true")[:400])
P(sh("cat /etc/resolv.conf | head -20"))

def curl(url, extra="", t=8):
    c = "curl -sS --max-time %d --connect-timeout 3 -o /tmp/bout -w 'HTTP=%{http_code} ip=%{remote_ip} t=%{time_connect} sz=%{size_download}' %s %s" % (t, extra, url)
    out = sh(c, t=t+8)
    body = sh("head -c 160 /tmp/bout | tr '\\n' ' '", t=5).strip()
    return out.strip()[:300] + " | BODY=" + body

P("== curl http 80 ==")
P("A nohost:", curl("http://%s/" % IP))
P("B host-img:", curl("http://%s/" % IP, "-H 'Host: img.engagement.rewardgateway.com'"))
P("C host-file:", curl("http://%s/favicon.ico" % IP, "-H 'Host: img.engagement.rewardgateway.com'"))
P("D h10:", curl("http://%s/" % IP, "--http1.0 -H 'Host: img.engagement.rewardgateway.com'"))
P("E post:", curl("http://%s/" % IP, "-X POST -d 'x=1' -H 'Host: img.engagement.rewardgateway.com'"))

P("== curl https 443 ==")
P("F resolve-hdr:", curl("https://img.engagement.rewardgateway.com/", "-k --resolve img.engagement.rewardgateway.com:443:%s " % IP))
P("G ip-sni:", curl("https://%s/" % IP, "-k"))
P("H ip-sni-host:", curl("https://%s/" % IP, "-k -H 'Host: img.engagement.rewardgateway.com'"))

P("== curl https 8443 ==")
P("I 8443:", curl("https://%s:8443/" % IP, "-k"))
P("J 8443 hdr:", curl("https://img.engagement.rewardgateway.com:8443/", "-k --resolve img.engagement.rewardgateway.com:8443:%s " % IP))

P("== raw 80 first bytes after send ==")
for req in [b"GET / HTTP/1.1\r\nHost: img.engagement.rewardgateway.com\r\n\r\n",
            b"GET / HTTP/1.0\r\n\r\n",
            b"PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n"]:
    try:
        s=socket.create_connection((IP,80),timeout=3)
        s.sendall(req); s.settimeout(4)
        try:
            d=s.recv(200)
            P("raw80 reply:", req[:20], "=>", repr(d[:120]))
        except socket.timeout:
            P("raw80 reply:", req[:20], "=> TIMEOUT")
        s.close()
    except Exception as e:
        P("raw80 err:", repr(e)[:100])
