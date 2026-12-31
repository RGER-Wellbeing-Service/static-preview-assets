import socket, ssl, sys, time, threading, os

HOSTS = sys.argv[1].split(',') if len(sys.argv) > 1 else []
DEADLINE = float(sys.argv[2]) if len(sys.argv) > 2 else 42.0
TMO = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0
MODES = sys.argv[4].split(',') if len(sys.argv) > 4 else ['tcp', 'tls13', 'tls12', 'nosni', 'http80']
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'
T0 = time.time()
OUT = []
LK = threading.Lock()
SEM = threading.Semaphore(60)


def P(*a):
    with LK:
        OUT.append('|'.join(str(x) for x in a))


def ctx(mode):
    c = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    c.check_hostname = False
    c.verify_mode = ssl.CERT_NONE
    if mode == 'tls13':
        c.minimum_version = ssl.TLSVersion.TLSv1_3
        c.maximum_version = ssl.TLSVersion.TLSv1_3
    elif mode == 'tls12':
        c.minimum_version = ssl.TLSVersion.TLSv1_2
        c.maximum_version = ssl.TLSVersion.TLSv1_2
    return c


def certcn(der):
    try:
        p = '/tmp/t37736/c_%d.pem' % threading.get_ident()
        open(p, 'w').write(ssl.DER_cert_to_PEM_cert(der))
        d = ssl._ssl._test_decode_cert(p)
        cn = ''
        for r in d.get('subject', ()):
            for k, v in r:
                if k == 'commonName':
                    cn = v
        return cn[:40]
    except Exception as e:
        return 'cnerr'


def one(host, mode):
    try:
        infos = socket.getaddrinfo(host, 443 if mode != 'http80' else 80, proto=socket.IPPROTO_TCP)
        ips = sorted(set(i[4][0] for i in infos if ':' not in i[4][0]))
    except Exception as e:
        P('V', host, mode, 'DNSERR', repr(e)[:60])
        return
    if not ips:
        P('V', host, mode, 'NOA')
        return
    ip = ips[0]
    with SEM:
        t = time.time()
        try:
            s = socket.create_connection((ip, 443 if mode != 'http80' else 80), timeout=TMO)
        except Exception as e:
            P('V', host, mode, ip, 'TCPERR', '%.1f' % (time.time() - t), repr(e)[:60])
            return
        ct = time.time() - t
        if mode == 'tcp':
            s.close()
            P('V', host, 'tcp443', ip, 'OK', '%.2fs' % ct)
            return
        if mode == 'http80':
            try:
                s.settimeout(TMO)
                s.sendall(('GET / HTTP/1.1\r\nHost: %s\r\nUser-Agent: %s\r\nAccept: */*\r\nConnection: close\r\n\r\n' % (host, UA)).encode())
                buf = b''
                while len(buf) < 800:
                    try:
                        d = s.recv(4096)
                    except socket.timeout:
                        break
                    if not d:
                        break
                    buf += d
                hd = buf.split(b'\r\n', 1)[0][:70].decode('latin1', 'replace')
                P('V', host, 'http80', ip, 'RESP', '%.1fs' % (time.time() - t), len(buf), hd)
            except Exception as e:
                P('V', host, 'http80', ip, 'ERR', '%.1fs' % (time.time() - t), repr(e)[:60])
            finally:
                try:
                    s.close()
                except Exception:
                    pass
            return
        # tls modes
        try:
            s.settimeout(TMO)
            ss = ctx(mode).wrap_socket(s, server_hostname=(None if mode == 'nosni' else host))
            tv = ss.version() or '?'
            der = ss.getpeercert(binary_form=True)
            cn = certcn(der) if der else 'nocert'
            P('V', host, mode, ip, 'TLS', tv, '%.1fs' % (time.time() - t), cn)
            try:
                ss.sendall(('GET / HTTP/1.1\r\nHost: %s\r\nUser-Agent: %s\r\nAccept: */*\r\nConnection: close\r\n\r\n' % (host, UA)).encode())
                buf = b''
                while len(buf) < 800:
                    try:
                        d = ss.recv(4096)
                    except socket.timeout:
                        break
                    if not d:
                        break
                    buf += d
                hd = buf.split(b'\r\n', 1)[0][:70].decode('latin1', 'replace')
                P('V', host, mode, 'HTTP', len(buf), hd)
            except Exception as e:
                P('V', host, mode, 'HTTPSERR', repr(e)[:60])
            try:
                ss.close()
            except Exception:
                pass
        except Exception as e:
            P('V', host, mode, ip, 'TLSERR', '%.1fs' % (time.time() - t), type(e).__name__, str(e)[:60])
            try:
                s.close()
            except Exception:
                pass


THS = []
for h in HOSTS:
    for m in MODES:
        th = threading.Thread(target=one, args=(h, m))
        th.daemon = True
        th.start()
        THS.append(th)
for th in THS:
    th.join(timeout=max(0.1, DEADLINE - (time.time() - T0)))
for l in OUT:
    print(l, flush=True)
print('DONE|%d|%.1fs' % (len(OUT), time.time() - T0), flush=True)