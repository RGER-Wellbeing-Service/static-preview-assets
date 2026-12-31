import socket, ssl, sys, time, threading

TMO = float(sys.argv[1]) if len(sys.argv) > 1 else 4.0
PAIRS = [
    ('50.18.3.154', 'argocd.prod.tangocard.com'),
    ('50.18.3.154', 'developers.tangocard.com'),
    ('50.18.3.154', 'www.google.com'),
    ('50.18.3.154', 'example.com'),
    ('50.18.3.154', 'api.tangocard.com'),
    ('50.18.3.154', 'auth.tangocard.com'),
    ('50.18.3.154', 'tangocard.com'),
    ('50.18.3.154', 'api.rewardgateway.net'),
    ('52.5.220.237', 'developers.tangocard.com'),
    ('52.5.220.237', 'mailhog.sandbox-bastion.tangocard.com'),
    ('52.5.220.237', 'tangocard.com'),
    ('16.144.215.181', 'developers.tangocard.com'),
    ('16.144.215.181', 'api.credential-vault-gamma.tangocard.com'),
    ('1.2.3.4', 'developers.tangocard.com'),
    ('1.2.3.4', 'example.com'),
    ('104.20.23.154', 'developers.tangocard.com'),
]
OUT = []
LK = threading.Lock()

def P(s):
    with LK:
        OUT.append(s)

def cn_of(der):
    try:
        import tempfile
        f = tempfile.NamedTemporaryFile(delete=False, suffix='.pem')
        f.write(ssl.DER_cert_to_PEM_cert(der).encode()); f.close()
        d = ssl._ssl._test_decode_cert(f.name)
        c = ''
        for r in d.get('subject', ()):
            for k, v in r:
                if k == 'commonName':
                    c = v
        sans = ','.join(v for t, v in d.get('subjectAltName', ()) if t == 'DNS')[:80]
        return 'CN=%s|SAN=%s' % (c[:50], sans)
    except Exception:
        return 'cn?'

def one(ip, sni):
    t = time.time()
    try:
        s = socket.create_connection((ip, 443), timeout=TMO)
    except Exception as e:
        P('S|%s|%s|TCPERR|%s' % (ip, sni, type(e).__name__))
        return
    try:
        c = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        c.check_hostname = False
        c.verify_mode = ssl.CERT_NONE
        s.settimeout(TMO)
        ss = c.wrap_socket(s, server_hostname=sni)
        tv = ss.version()
        der = ss.getpeercert(binary_form=True)
        info = cn_of(der)
        P('S|%s|%s|TLS|%s|%.1fs|%s' % (ip, sni, tv, time.time() - t, info))
        try:
            ss.sendall(('GET / HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\nConnection: close\r\n\r\n' % sni).encode())
            buf = b''
            while len(buf) < 500:
                try:
                    d = ss.recv(4096)
                except socket.timeout:
                    break
                if not d:
                    break
                buf += d
            P('S|%s|%s|HTTP|%d|%s' % (ip, sni, len(buf), buf[:120].decode('latin1', 'replace').replace('\r', ' ').replace('\n', ' ')))
        except Exception as e:
            P('S|%s|%s|HTTPSERR|%s' % (ip, sni, type(e).__name__))
        ss.close()
    except Exception as e:
        P('S|%s|%s|TLSERR|%.1fs|%s|%s' % (ip, sni, time.time() - t, type(e).__name__, str(e)[:70]))
        try:
            s.close()
        except Exception:
            pass

ths = [threading.Thread(target=one, args=(ip, sni)) for ip, sni in PAIRS]
for t in ths:
    t.start()
for t in ths:
    t.join(timeout=15)
for l in OUT:
    print(l, flush=True)
print('END')