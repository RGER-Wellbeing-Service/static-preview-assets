#!/usr/bin/env python3
# i32321 phase C: SNI/Host variations + internal Wellbeing Squid as alternative egress
import socket, ssl, time

T0 = time.time()
def left(): return 190 - (time.time() - T0)
def out(*a): print(*a, flush=True)

HOSTS = [('devdav.storedvalue.com', '65.82.130.242'),
         ('certdav.storedvalue.com', '65.82.130.76'),
         ('qadav.storedvalue.com', '65.82.130.241')]

def raw(ip, port, data, timeout=6):
    t = time.time()
    try:
        s = socket.socket(); s.settimeout(4); s.connect((ip, port))
    except Exception as e:
        return 'CONN_ERR %s' % str(e)[:40]
    try:
        s.settimeout(timeout); s.sendall(data)
        buf = b''
        while len(buf) < 400 and time.time() - t < timeout:
            try: c = s.recv(400 - len(buf))
            except socket.timeout: break
            except Exception as e: return 'RECV_ERR %s' % str(e)[:40]
            if not c: break
            buf += c
        return ('R(%ds) ' % int(time.time()-t)) + buf.decode('latin1', 'replace').replace('\r', '').replace('\n', ' | ')[:220] if buf else 'EMPTY(%ds)' % int(time.time()-t)
    except Exception as e:
        return 'ERR %s' % str(e)[:60]
    finally:
        try: s.close()
        except Exception: pass

def tls_try(ip, port, sni, host, timeout=8):
    t = time.time()
    try:
        s = socket.socket(); s.settimeout(4); s.connect((ip, port))
    except Exception as e:
        return 'CONN_ERR %s' % str(e)[:40]
    ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
    s.settimeout(timeout)
    try:
        s = ctx.wrap_socket(s, server_hostname=sni)
    except Exception as e:
        return 'TLS_ERR(%ds) %s' % (int(time.time()-t), str(e)[:60])
    try:
        s.sendall(('GET / HTTP/1.1\r\nHost: %s\r\nConnection: close\r\n\r\n' % host).encode())
        buf = b''
        while len(buf) < 300:
            try: c = s.recv(300 - len(buf))
            except socket.timeout: break
            if not c: break
            buf += c
        return 'TLS_OK(%ds) %s' % (int(time.time()-t), buf.decode('latin1','replace').replace('\r','').replace('\n',' | ')[:200])
    except Exception as e:
        return 'TLS_SEND_ERR %s' % str(e)[:60]
    finally:
        try: s.close()
        except Exception: pass

# 1) SNI=dav.storedvalue.com on each variant IP:443
for n, ip in HOSTS:
    if left() < 50: break
    out('SNI_dav|%s|%s' % (ip, tls_try(ip, 443, 'dav.storedvalue.com', n, 8)[:240]))
# 2) Host: dav.storedvalue.com on :80
for n, ip in HOSTS:
    if left() < 40: break
    d = ('GET / HTTP/1.1\r\nHost: dav.storedvalue.com\r\nUser-Agent: Mozilla/5.0\r\nConnection: close\r\n\r\n').encode()
    out('HOST_dav|%s|%s' % (ip, raw(ip, 80, d, 6)[:240]))
# 3) internal Wellbeing squid as forward proxy (absolute URI + CONNECT)
SQ = ['10.31.169.148', '10.31.221.97', '10.31.242.36']
for sq in SQ:
    if left() < 25: break
    d = b'GET http://65.82.130.242/ HTTP/1.1\r\nHost: devdav.storedvalue.com\r\nUser-Agent: Mozilla/5.0\r\nConnection: close\r\n\r\n'
    out('SQabs|%s|%s' % (sq, raw(sq, 80, d, 6)[:240]))
    d2 = b'CONNECT 65.82.130.242:443 HTTP/1.1\r\nHost: 65.82.130.242:443\r\nUser-Agent: Mozilla/5.0\r\n\r\n'
    out('SQcon|%s|%s' % (sq, raw(sq, 80, d2, 6)[:200]))
out('DONE', int(time.time() - T0))
