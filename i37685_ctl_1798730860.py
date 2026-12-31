import sys, os, socket, ssl, time, subprocess

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'
TMP = '/tmp/t37685'
os.makedirs(TMP, exist_ok=True)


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
        return 'CN=%s|iss=%s|san=%s' % (cn[:46], org[:18], ','.join(sans)[:56])
    except Exception as e:
        return 'cert_err=%r' % (e,)


CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def probe(host, path='/', timeout=8):
    try:
        infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
        ips = sorted(set(i[4][0] for i in infos if ':' not in i[4][0]))
    except Exception as e:
        print('P|%s|DNSERR|%r' % (host, e), flush=True)
        return
    if not ips:
        print('P|%s|NOA' % host, flush=True)
        return
    for ip in ips[:2]:
        t0 = time.time()
        ss = None
        try:
            s = socket.create_connection((ip, 443), timeout=timeout)
            s.settimeout(timeout)
            ss = CTX.wrap_socket(s, server_hostname=host)
            tls = ss.version() or '?'
            der = ss.getpeercert(binary_form=True)
            ci = certinfo(der) if der else 'nocert'
            ss.sendall(('GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: %s\r\nAccept: */*\r\nConnection: close\r\n\r\n'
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

            print('P|%s|%s|TLS=%s|%.1fs|%s|%s|ct=%s|loc=%s|srv=%s|b=%s' % (
                host, ip, tls, time.time() - t0, ci,
                (hd[0] if hd else '?')[:44], g('content-type')[:28], g('location')[:50],
                g('server')[:24], body[:80].decode('latin1', 'replace').replace('\n', ' ').replace('\r', ' ')), flush=True)
            return
        except Exception as e:
            print('P|%s|%s|ERR|%.1fs|%r' % (host, ip, time.time() - t0, e), flush=True)
            try:
                ss and ss.close()
            except Exception:
                pass


print('ID|' + subprocess.run("hostname; id -u; which curl openssl python3 2>/dev/null | tr '\\n' ','", shell=True, capture_output=True, text=True).stdout.strip().replace('\n', ';')[:200], flush=True)
print('ENV|' + ','.join('%s=%s' % (k, v) for k, v in os.environ.items() if 'proxy' in k.lower())[:300], flush=True)
print('IP|' + subprocess.run("curl -s -m 6 https://api.ipify.org; echo -n ' / '; curl -s -m 6 http://checkip.amazonaws.com", shell=True, capture_output=True, text=True).stdout.strip()[:120], flush=True)
print('CURLV|' + subprocess.run("curl -V | head -1", shell=True, capture_output=True, text=True).stdout.strip()[:160], flush=True)

hosts = sys.argv[1].split(',')
for h in hosts:
    probe(h)
print('DONE')