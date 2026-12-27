import socket, ssl

IPS = ['54.73.131.134', '54.220.210.235', '52.48.213.89']
RX = 'xexec-redirects.production.core.rg-cdn.net'

def probe(ip, port, sni, host, t=4.0):
    try:
        s = socket.create_connection((ip, port), timeout=t); s.settimeout(t)
        cs = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); cs.check_hostname = False; cs.verify_mode = ssl.CERT_NONE
        s = cs.wrap_socket(s, server_hostname=sni)
        der = s.getpeercert(binary_form=True)
        cn = ''
        try:
            pem = ssl.DER_cert_to_PEM_cert(der); fn = '/tmp/p%du_%s.pem' % (port, ip.replace('.', '_'))
            open(fn, 'w').write(pem); c = ssl._ssl._test_decode_cert(fn)
            for r in c.get('subject', ()):
                for k, v in r:
                    if k == 'commonName': cn = v
            sans = [v for (k2, v) in c.get('subjectAltName', ()) if k2 == 'DNS'][:6]
        except Exception as e:
            sans = ['capterr:%s' % type(e).__name__]
        s.sendall(('GET / HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nConnection: close\r\n\r\n' % host).encode())
        d = b''
        while len(d) < 900:
            try: x = s.recv(2048)
            except Exception: break
            if not x: break
            d += x
        s.close()
        head, _, body = d.partition(b'\r\n\r\n')
        lines = head.decode('latin1', 'replace').split('\r\n')
        hd = {}
        for l in lines[1:]:
            if ':' in l:
                k, v = l.split(':', 1); hd[k.strip().lower()] = v.strip()
        return 'ST=%s srv=%s loc=%s len=%d cn=%s sans=%s' % (
            (lines[0] if lines else 'EMPTY')[:32], hd.get('server', '')[:16], hd.get('location', '')[:50],
            len(body), cn[:30], str(sans)[:90])
    except Exception as e:
        return 'ERR %s %s' % (type(e).__name__, str(e)[:50])

print('== 8443 probes')
for ip in IPS:
    print('P8443', ip, 'xexec.com:', probe(ip, 8443, 'xexec.com', 'xexec.com'))
for ip in IPS:
    print('P8443', ip, 'RX:', probe(ip, 8443, RX, RX))
print('== 8443 with other hosts')
for host in ['xexec-redirects.production.core.rg-cdn.net', 'localhost', 'default']:
    print('P8443b', host[:20], probe(IPS[0], 8443, host, host)[:140])
print('DONE')
