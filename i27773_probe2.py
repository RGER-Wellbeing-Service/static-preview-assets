import socket, ssl, time

hosts = [('portal.storedvalue.com', '65.82.130.73'),
         ('wbicert.storedvalue.com', '65.82.130.108'),
         ('webservices-cert.storedvalue.com', '65.82.130.132'),
         ('svc-cert.storedvalue.com', '65.82.130.222'),
         ('sftp.storedvalue.com', '65.82.130.38')]

def tcp_tls(host, ip, port=443, tmo=7):
    try:
        t0 = time.time(); s = socket.create_connection((ip, port), timeout=tmo); tc = time.time()-t0
    except Exception as e:
        print('TCPFAIL %s %s:%d %s %s' % (host, ip, port, type(e).__name__, str(e)[:50])); return
    ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
    try:
        s.settimeout(tmo); t0 = time.time()
        ss = ctx.wrap_socket(s, server_hostname=host); ts = time.time()-t0
        print('TLSOK %s %s tcp=%.2f tls=%.2f %s' % (host, ip, tc, ts, ss.version()))
        try:
            ss.settimeout(4); ss.sendall(('GET / HTTP/1.0\r\nHost: %s\r\n\r\n' % host).encode()); d = ss.recv(300)
            print('  HTTP %r' % d[:150])
        except Exception as e:
            print('  HTTPERR %s %s' % (type(e).__name__, str(e)[:60]))
        ss.close()
    except Exception as e:
        print('TLSERR %s %s tcp=%.2f tls=%.2f %s %s' % (host, ip, tc, time.time()-t0, type(e).__name__, str(e)[:70]))
        try: s.close()
        except Exception: pass

for h, ip in hosts:
    tcp_tls(h, ip)
    # plain HTTP on 443
    try:
        s = socket.create_connection((ip, 443), timeout=5); s.settimeout(4)
        s.sendall(('GET / HTTP/1.0\r\nHost: %s\r\n\r\n' % h).encode())
        d = s.recv(300); print('PLAIN443 %s %r' % (h, d[:120])); s.close()
    except Exception as e:
        print('PLAIN443 %s ERR %s %s' % (h, type(e).__name__, str(e)[:40]))
    # port 80
    try:
        s = socket.create_connection((ip, 80), timeout=5); s.settimeout(4)
        s.sendall(('GET / HTTP/1.0\r\nHost: %s\r\n\r\n' % h).encode())
        d = s.recv(300); print('PORT80 %s %r' % (h, d[:120])); s.close()
    except Exception as e:
        print('PORT80 %s ERR %s %s' % (h, type(e).__name__, str(e)[:40]))
