import socket, time, re

IP = '52.49.32.208'

def mgr(what, timeout=15, maxread=300000):
    s = socket.create_connection((IP, 80), timeout=5); s.settimeout(timeout)
    s.sendall(('GET cache_object://localhost/%s HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n' % what).encode())
    d = b''
    while True:
        try: x = s.recv(65536)
        except socket.timeout: break
        if not x: break
        d += x
        if len(d) > maxread: break
    s.close()
    return d.split(b'\r\n\r\n', 1)[1] if b'\r\n\r\n' in d else d

def stats():
    t = mgr('ipcache').decode('utf8', 'replace')
    out = {}
    for k, pat in [('req', r'IPcache Requests:\s*(\d+)'), ('hit', r'IPcache Hits:\s*(\d+)'),
                   ('neg', r'IPcache Negative Hits:\s*(\d+)'), ('num', r'IPcache Numeric Hits:\s*(\d+)'),
                   ('miss', r'IPcache Misses:\s*(\d+)')]:
        m = re.search(pat, t)
        out[k] = int(m.group(1)) if m else -1
    return out, t

def connect(host, tgt='example.com:443', to=15):
    t0 = time.time()
    try:
        s = socket.create_connection((IP, 80), timeout=5); s.settimeout(to)
        s.sendall(('CONNECT %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: x\r\n\r\n' % (tgt, host)).encode())
        d = b''
        while True:
            try: x = s.recv(4096)
            except socket.timeout: break
            if not x: break
            d += x
            if b'\r\n\r\n' in d:
                m = re.search(rb'Content-Length:\s*(\d+)', d)
                need = int(m.group(1)) if m else 0
                if len(d.split(b'\r\n\r\n', 1)[1]) >= need: break
        s.close()
        return time.time() - t0, d
    except Exception as e:
        return time.time() - t0, ('ERR %s %s' % (type(e).__name__, str(e)[:40])).encode()

base, _ = stats()
print('BASE', base)
for host in ['52.49.32.208', '1.2.3.4', '10.32.169.237', '52.49.32.208:80', 'example.com']:
    dt, d = connect(host)
    st, t = stats()
    delta = {k: st[k] - base[k] for k in base}
    base = st
    head = d.split(b'\r\n\r\n', 1)
    body = head[1] if len(head) > 1 else b''
    line = head[0].split(b'\r\n')[0].decode('latin1')
    print('--- HOST', host, 'dt=%.2f' % dt, line, 'DELTA', delta)
    print('BODY[' + str(len(body)) + ']', body.decode('utf8', 'replace').replace('\n', ' '))
    if host == '52.49.32.208':
        # list ipcache entries containing this literal line-wise with neighboring context
        hits = [l for l in t.split('\n') if '52.49.32.208' in l]
        print('IPCL', len(hits))
        for h in hits[:4]: print('L>', h[:120])
print('DONE')
