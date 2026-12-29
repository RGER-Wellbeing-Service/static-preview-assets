#!/usr/bin/env python3
# i32321 phase B: longer-timeout + alt ports/SNI from thumbor.wb container egress
import socket, ssl, time

T0 = time.time()
def left(): return 200 - (time.time() - T0)
def out(*a): print(*a, flush=True)

HOSTS = [('devdav.storedvalue.com', '65.82.130.242'),
         ('certdav.storedvalue.com', '65.82.130.76'),
         ('qadav.storedvalue.com', '65.82.130.241')]

def http_try(ip, port, host, tls=False, sni=None, method='GET', path='/', timeout=15, body=None):
    t = time.time()
    try:
        s = socket.socket(); s.settimeout(4); s.connect((ip, port))
    except Exception as e:
        return 'CONN_ERR %r' % (str(e)[:50],)
    try:
        if tls:
            ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
            s.settimeout(timeout)
            try:
                s = ctx.wrap_socket(s, server_hostname=(sni if sni is not None else host))
            except Exception as e:
                return 'TLS_ERR(%ds) %s' % (int(time.time()-t), str(e)[:70])
            try:
                ci = s.getpeercert(binary_form=True) or b''
                cnm = ''
                for k, v in (s.getpeercert() or {}).get('subject', ()):
                    if k == 'commonName': cnm = v
                out('  TLSOK %s:%d sni=%s cn=%s' % (ip, port, (sni if sni is not None else host), cnm[:50]))
            except Exception: pass
        s.settimeout(timeout)
        bdy = body or b''
        r = ('%s %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\n%sConnection: close\r\n\r\n'
             % (method, path, host, ('Content-Length: %d\r\n' % len(bdy)) if bdy else '')).encode() + bdy
        s.sendall(r)
        data = b''; t1 = time.time()
        while len(data) < 500 and time.time() - t1 < timeout:
            try: c = s.recv(500 - len(data))
            except socket.timeout: break
            except Exception as e:
                return 'RECV_ERR(%ds) %r data=%d' % (int(time.time()-t), str(e)[:50], len(data))
            if not c: break
            data += c
        s.close()
        if not data: return 'EMPTY(%ds)' % int(time.time()-t)
        head = data.decode('latin1', 'replace').replace('\r', '').split('\n\n')[0].replace('\n', ' | ')[:200]
        bd = ' :: ' + data.decode('latin1', 'replace').split('\n\n', 1)[1][:80].replace('\n', ' ') if '\n\n' in data.decode('latin1', 'replace') else ''
        return 'R(%ds) %s%s' % (int(time.time()-t), head, bd)
    except Exception as e:
        return 'ERR %r' % (str(e)[:70],)
    finally:
        try: s.close()
        except Exception: pass

for n, ip in HOSTS:
    if left() < 40: out('TIMEUP'); break
    out('=== %s %s' % (n, ip))
    out('443|tls|%s' % http_try(ip, 443, n, tls=True, timeout=20)[:300])
    if left() < 30: out('TIMEUP'); break
    out('443|nosni|%s' % http_try(ip, 443, n, tls=True, sni=None, timeout=12)[:200])
    if left() < 30: out('TIMEUP'); break
    out('8443|tls|%s' % http_try(ip, 8443, n, tls=True, timeout=12)[:300])
    if left() < 20: out('TIMEUP'); break
    out('80|GET|%s' % http_try(ip, 80, n, tls=False, timeout=12)[:300])
    if left() < 15: out('TIMEUP'); break
    out('8080|GET|%s' % http_try(ip, 8080, n, tls=False, timeout=8)[:200])
out('DONE', int(time.time() - T0))
