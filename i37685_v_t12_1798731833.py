import sys, os, socket, ssl, time

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'
TMP = '/tmp/t37685'
os.makedirs(TMP, exist_ok=True)

DEADLINE = float(sys.argv[1]) if len(sys.argv) > 1 else 40.0
HOSTS = sys.argv[2].split(',') if len(sys.argv) > 2 else []
MODE = sys.argv[3] if len(sys.argv) > 3 else 'std'
PORT = int(sys.argv[4]) if len(sys.argv) > 4 else 443
PATH = sys.argv[5] if len(sys.argv) > 5 else '/'
T0 = time.time()
TIMEOUT = float(sys.argv[6]) if len(sys.argv) > 6 else 5.0


def certinfo(der):
    try:
        p = os.path.join(TMP, 'c.pem')
        open(p, 'w').write(ssl.DER_cert_to_PEM_cert(der))
        d = ssl._ssl._test_decode_cert(p)
        cn = ''
        for rdn in d.get('subject', ()):
            for k, v in rdn:
                if k == 'commonName':
                    cn = v
        org = ''
        for rdn in d.get('issuer', ()):
            for k, v in rdn:
                if k == 'organizationName':
                    org = v
        sans = [v for t, v in d.get('subjectAltName', ()) if t == 'DNS'][:4]
        return 'CN=%s|iss=%s|san=%s' % (cn[:44], org[:16], ','.join(sans)[:52])
    except Exception as e:
        return 'cert_err=%r' % (e,)


def mkssl(mode):
    c = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    c.check_hostname = False
    c.verify_mode = ssl.CERT_NONE
    if mode == 't12':
        c.minimum_version = ssl.TLSVersion.TLSv1_2
        c.maximum_version = ssl.TLSVersion.TLSv1_2
    elif mode == 't13':
        c.minimum_version = ssl.TLSVersion.TLSv1_3
    return c


def probe(host, path='/'):
    t0 = time.time()
    try:
        infos = socket.getaddrinfo(host, PORT, proto=socket.IPPROTO_TCP)
        ips = sorted(set(i[4][0] for i in infos if ':' not in i[4][0]))
    except Exception as e:
        print('P|%s|DNSERR|%r' % (host, e), flush=True)
        return
    if not ips:
        print('P|%s|NOA' % host, flush=True)
        return
    for ip in ips[:2]:
        t1 = time.time()
        ss = None
        try:
            s = socket.create_connection((ip, PORT), timeout=TIMEOUT)
        except Exception as e:
            print('P|%s|%s|TCPERR|%.1fs|%r' % (host, ip, time.time() - t1, e), flush=True)
            continue
        if MODE == 'http':
            try:
                s.settimeout(TIMEOUT)
                s.sendall(('GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: %s\r\nAccept: */*\r\nConnection: close\r\n\r\n'
                           % (path, host, UA)).encode())
                buf = b''
                while len(buf) < 1200:
                    try:
                        d = s.recv(4096)
                    except socket.timeout:
                        break
                    if not d:
                        break
                    buf += d
                head, _, body = buf.partition(b'\r\n\r\n')
                hd = head.decode('latin1', 'replace').split('\r\n')
                print('H|%s|%s|%.1fs|%s|len=%d|b=%s' % (host, ip, time.time() - t1,
                      (hd[0] if hd else '?')[:50], len(body),
                      body[:100].decode('latin1', 'replace').replace('\n', ' ').replace('\r', ' ')), flush=True)
                s.close()
                return
            except Exception as e:
                print('H|%s|%s|ERR|%r' % (host, ip, e), flush=True)
                try:
                    s.close()
                except Exception:
                    pass
                continue
        try:
            s.settimeout(TIMEOUT)
            if MODE == 'nosni':
                ss = mkssl('std').wrap_socket(s, server_hostname=None)
            else:
                ss = mkssl(MODE).wrap_socket(s, server_hostname=host)
            tls = ss.version() or '?'
            der = ss.getpeercert(binary_form=True)
            ci = certinfo(der) if der else 'nocert'
        except Exception as e:
            print('P|%s|%s|TLSERR|%.1fs|%r' % (host, ip, time.time() - t1, e), flush=True)
            try:
                s.close()
            except Exception:
                pass
            continue
        try:
            ss.sendall(('GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: %s\r\nAccept: */*\r\nAccept-Language: en-US,en;q=0.9\r\nConnection: close\r\n\r\n'
                        % (path, host, UA)).encode())
            buf = b''
            while len(buf) < 1200:
                try:
                    d = ss.recv(4096)
                except socket.timeout:
                    break
                if not d:
                    break
                buf += d
            ss.close()
            head, _, body = buf.partition(b'\r\n\r\n')
            hd = head.decode('latin1', 'replace').split('\r\n')

            def g(n):
                for x in hd[1:]:
                    if x.lower().startswith(n + ':'):
                        return x.split(':', 1)[1].strip()
                return ''

            print('P|%s|%s|%s|%.1fs|%s|%s|ct=%s|loc=%s|srv=%s|len=%d|b=%s' % (
                host, ip, tls, time.time() - t1, ci,
                (hd[0] if hd else '?')[:44], g('content-type')[:26], g('location')[:50],
                g('server')[:22], len(body), body[:80].decode('latin1', 'replace').replace('\n', ' ').replace('\r', ' ')), flush=True)
            return
        except Exception as e:
            print('P|%s|%s|%s|%.1fs|HTTPSERR|%r' % (host, ip, tls, time.time() - t1, e), flush=True)
            try:
                ss.close()
            except Exception:
                pass
            continue


done = []
for i, h in enumerate(HOSTS):
    if time.time() - T0 > DEADLINE:
        print('MORE|' + ','.join(HOSTS[i:]), flush=True)
        break
    probe(h, PATH)
    done.append(h)
print('DONE|%d/%d|%.1fs' % (len(done), len(HOSTS), time.time() - T0))