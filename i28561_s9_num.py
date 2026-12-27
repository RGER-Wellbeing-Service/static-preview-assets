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

def stats(page):
    t = page.decode('utf8', 'replace')
    out = {}
    for k in ['Entries Cached', 'Requests', 'Hits', 'Negative Hits', 'Numeric Hits', 'Misses']:
        m = re.search(r'%s[^:]*:\s*(\d+)' % k, t)
        if m: out[k] = int(m.group(1))
    return out

def connect(host, tgt='example.com:443', to=15):
    t0 = time.time()
    try:
        s = socket.create_connection((IP, 80), timeout=5); s.settimeout(to)
        s.sendall(('CONNECT %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: x\r\n\r\n' % (tgt, host)).encode())
        d = b''
        first = None
        while True:
            try: x = s.recv(4096)
            except socket.timeout: break
            if not x: break
            if first is None: first = time.time() - t0
            d += x
            if b'\r\n\r\n' in d:
                m = re.search(rb'Content-Length:\s*(\d+)', d)
                need = int(m.group(1)) if m else 0
                if len(d.split(b'\r\n\r\n', 1)[1]) >= need:
                    break
        s.close()
        return first, time.time() - t0, d
    except Exception as e:
        return None, time.time() - t0, ('ERR %s %s' % (type(e).__name__, str(e)[:40])).encode()

p0 = mgr('ipcache')
print('PRE', stats(p0))
print('PREHEAD', p0[:420].decode('utf8', 'replace').replace('\n', ' | '))

for host in ['52.49.32.208', '10.32.169.237']:
    ft, dt, d = connect(host)
    print('HOST', host, 'first=%.2f total=%.2f' % (ft or -1, dt))
    print('RESP', d[:420].decode('latin1', 'replace').replace('\r\n', '|'))

p1 = mgr('ipcache')
print('POST', stats(p1))
t = p1.decode('utf8', 'replace')
for needle in ['52.49.32.208', '10.32.169.237', 'example.com']:
    hits = [l for l in t.split('\n') if needle in l]
    print('IPCLINE', needle, len(hits), hits[:2])
print('DONE')
