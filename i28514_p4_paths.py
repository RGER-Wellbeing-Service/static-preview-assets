import socket, ssl, time, re

H = 'rg-pma.production.aws.rewardgateway.net'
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
        return head.decode('latin1'), bd
    except Exception as e:
        return 'ERR %s %s' % (type(e).__name__, str(e)[:60]), b''

def title_of(bd):
    t = re.findall(rb'<title[^>]*>(.*?)</title>', bd[:5000], re.S | re.I)
    return t[0].decode('utf8', 'replace').strip()[:60] if t else ''

# 1) analyze the .php 404 page
hd, bd = fetch(H, 443, '/phpmyadmin/index.php')
txt = bd.decode('utf8', 'replace')
print('STATUS', hd.split('\r\n')[0], 'len', len(bd), 'title', title_of(bd))
print('FORMS', re.findall(r'<form[^>]*>', txt)[:5])
print('INPUTS', re.findall(r'<input[^>]*name="([^"]+)"[^>]*>', txt)[:10])
print('LINKS', re.findall(r'href="([^"]{1,60})"', txt)[:10])
print('KW', {k: len(re.findall(k, txt, re.I)) for k in ['phpmyadmin', 'mysql', 'login', 'password', 'token', 'error', 'not found', '404', 'jquery']})
plain = re.sub(r'<script.*?</script>', ' ', txt, flags=re.S | re.I)
plain = re.sub(r'<style.*?</style>', ' ', plain, flags=re.S | re.I)
plain = re.sub(r'<[^>]+>', ' ', plain)
plain = re.sub(r'\s+', ' ', plain).strip()
print('TEXT', plain[:600])

# 2) path sweep
paths = ['/phpmyadmin/', '/phpMyAdmin/', '/PMA/', '/pma/', '/phpmyadmin/index.php', '/phpMyAdmin/index.php',
         '/phpmyadmin/setup/', '/phpmyadmin/setup/index.php', '/phpmyadmin/ChangeLog', '/phpmyadmin/LICENSE',
         '/phpmyadmin/README', '/phpmyadmin/robots.txt', '/phpmyadmin/config.inc.php', '/phpmyadmin/phpinfo.php',
         '/phpinfo.php', '/info.php', '/test.php', '/index.php', '/adminer.php', '/dbadmin/', '/mysql/',
         '/myadmin/', '/sql/', '/db/', '/phpmyadmin2/', '/phpmyadmin4/', '/phpMyAdmin4/', '/phpmyadmin/js/messages.php']
for p in paths:
    h, b = fetch(H, 443, p)
    st = h.split('\r\n')[0] if h else ''
    ct = ''
    loc = ''
    px = ''
    for l in h.split('\r\n'):
        if l.lower().startswith('content-type:'): ct = l.split(':', 1)[1].strip()
        if l.lower().startswith('location:'): loc = l.split(':', 1)[1].strip()
        if l.lower().startswith('x-powered-by:'): px = l.split(':', 1)[1].strip()
    print('P', p, st.replace('HTTP/1.1 ', '').replace(' Not Found',''), len(b), loc or '-', px or '-', title_of(b)[:30])
