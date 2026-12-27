import socket, ssl, time, re

H = 'rg-pma.production.aws.rewardgateway.net'
CORE = 'rg-pma.production.core.rg-cdn.net'
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

def fetch(host, port, path, hosthdr=None, sni=None, timeout=8, maxread=200000):
    t0 = time.time()
    try:
        s = socket.create_connection((host, port), timeout=timeout)
        if port == 443:
            s = ctx.wrap_socket(s, server_hostname=sni or hosthdr or host)
        s.settimeout(timeout)
        s.sendall(('GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\nConnection: close\r\n\r\n' % (path, hosthdr or host)).encode())
        d = b''
        while True:
            x = s.recv(65536)
            if not x: break
            d += x
            if len(d) > maxread: break
        head, _, bd = d.partition(b'\r\n\r\n')
        return head.decode('latin1'), bd, time.time() - t0
    except Exception as e:
        return 'ERR %s %s' % (type(e).__name__, str(e)[:90]), b'', time.time() - t0

hd, bd, dt = fetch(H, 443, '/phpmyadmin/index.php')
print('STATUS', hd.split('\r\n')[0] if hd else '', 'len', len(bd))
open('/tmp/i28514_pma_index.html', 'wb').write(bd)

# core IP probes
ips = ['52.211.245.58', '52.49.32.208', '63.32.253.39']
for ip in ips:
    op = []
    for p in [80, 443, 3306, 8080, 8443, 8000, 9000]:
        s = socket.socket(); s.settimeout(2)
        try:
            if s.connect_ex((ip, p)) == 0: op.append(p)
        except Exception: pass
        finally: s.close()
    print('CORE', ip, 'ports', op)
    h2, b2, d2 = fetch(ip, 443, '/', CORE, CORE, timeout=8)
    print(' https443', h2.split('\r\n')[0] if h2 else '', len(b2), '%.1fs' % d2, repr(b2[:100]))
    h3, b3, d3 = fetch(ip, 80, '/', CORE, None, timeout=8)
    print(' http80', h3.split('\r\n')[0] if h3 else '', len(b3), '%.1fs' % d3, repr(b3[:100]))

print('HTML_BEGIN')
print(bd[:5000].decode('utf8', 'replace'))
print('HTML_END')
