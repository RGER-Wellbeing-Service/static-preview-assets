import socket, re, time, sys

IPS = ['10.31.169.148', '10.31.221.97', '10.31.242.36']
WHAT = ['info', 'active_requests', 'client_list', 'objects', 'counters', 'fqdncache', 'ipcache']


def mgr(ip, what, timeout=6, maxread=400000):
    try:
        s = socket.create_connection((ip, 80), timeout=3)
        s.settimeout(timeout)
        s.sendall(('GET cache_object://localhost/%s HTTP/1.1\r\nHost: localhost\r\nUser-Agent: Mozilla/5.0\r\nConnection: close\r\n\r\n' % what).encode())
        d = b''
        while True:
            x = s.recv(65536)
            if not x:
                break
            d += x
            if len(d) > maxread:
                break
        s.close()
        return d
    except Exception as e:
        return ('ERR %r' % e).encode()


for ip in IPS:
    print('==== IP', ip, flush=True)
    for what in WHAT:
        t0 = time.time()
        d = mgr(ip, what)
        body = d.split(b'\r\n\r\n', 1)[1] if b'\r\n\r\n' in d else d
        status = d.split(b'\r\n', 1)[0][:80].decode('latin1', 'replace')
        txt = body.decode('utf8', 'replace')
        kw = [l.strip() for l in txt.split('\n') if any(k in l.lower() for k in ['storedvalue', 'svs', 'dxcrg', 'dxrwg', 'wbiprod', 'currys', 'smartpay', '65.82.130'])]
        print('-- %s %s len=%d %.1fs KW=%d' % (what, status, len(body), time.time() - t0, len(kw)), flush=True)
        if what in ('info', 'client_list', 'counters'):
            print(txt[:600].replace('\n', ' | '), flush=True)
        if kw:
            for l in kw[:20]:
                print('   KW:', l[:180], flush=True)
        if what == 'active_requests':
            conns = re.findall(r'Connection: (0x[0-9a-f]+)', txt)
            rem = re.findall(r'remote: (\S+)', txt)
            loc = re.findall(r'local: (\S+)', txt)
            uri = re.findall(r'\nuri (\S+)', txt)
            lt = re.findall(r'logType (\S+)', txt)
            print('   conns=%d pairs=%s' % (len(conns), list(zip(rem, loc))[:10]), flush=True)
            print('   uris=%s' % uri[:10], flush=True)
            print('   lt=%s' % lt[:10], flush=True)
print('DONE')
