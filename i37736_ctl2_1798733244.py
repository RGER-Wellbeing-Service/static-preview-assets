import socket, ssl, sys, time, threading

TMO = float(sys.argv[1]) if len(sys.argv) > 1 else 4.0
TESTS = [
    ('https', 'api.tangocard.com', 443),
    ('https', 'auth.tangocard.com', 443),
    ('https', 'integration-api.tangocard.com', 443),
    ('https', 'tango-portal.tangocard.com', 443),
    ('https', 'www.tangocard.com', 443),
    ('https', 'developers.tangocard.com', 443),
    ('https', 'api.rewardgateway.net', 443),
    ('https', 'gigya.tangocard.com', 443),
    ('https', '52.5.220.237', 8443, 'svs.sandbox-bastion.tangocard.com'),
    ('https', '52.5.220.237', 8443, 'mailhog.sandbox-bastion.tangocard.com'),
]
OUT = []
LK = threading.Lock()

def P(s):
    with LK:
        OUT.append(s)

def one(t):
    kind, host, port = t[0], t[1], t[2]
    sni = t[3] if len(t) > 3 else host
    t0 = time.time()
    try:
        try:
            ip = socket.gethostbyname(host)
        except Exception:
            ip = host
        if ip != host:
            P('R|%s|dns=%s' % (host, ip))
        s = socket.create_connection((ip, port), timeout=TMO)
        try:
            c = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            c.check_hostname = False
            c.verify_mode = ssl.CERT_NONE
            s.settimeout(TMO)
            ss = c.wrap_socket(s, server_hostname=sni)
            tv = ss.version()
            P('K|%s:%d|sni=%s|TLS|%s|%.1fs' % (host, port, sni, tv, time.time() - t0))
            try:
                ss.sendall(('GET / HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nConnection: close\r\n\r\n' % sni).encode())
                buf = b''
                while len(buf) < 400:
                    try:
                        d = ss.recv(4096)
                    except socket.timeout:
                        break
                    if not d:
                        break
                    buf += d
                P('K|%s:%d|HTTP|%d|%s' % (host, port, len(buf), buf[:80].decode('latin1', 'replace').replace('\r', ' ').replace('\n', ' ')))
                ss.close()
            except Exception as e:
                P('K|%s:%d|HTTPSERR|%s' % (host, port, type(e).__name__))
        except Exception as e:
            P('K|%s:%d|sni=%s|TLSERR|%.1fs|%s' % (host, port, sni, time.time() - t0, type(e).__name__))
            try:
                s.close()
            except Exception:
                pass
    except Exception as e:
        P('K|%s:%d|TCPERR|%.1fs|%s' % (host, port, time.time() - t0, type(e).__name__))

ths = [threading.Thread(target=one, args=(t,)) for t in TESTS]
for t in ths:
    t.start()
for t in ths:
    t.join(timeout=15)
for l in OUT:
    print(l, flush=True)
print('END')