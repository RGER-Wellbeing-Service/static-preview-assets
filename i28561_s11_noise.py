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
                   ('miss', r'IPcache Misses:\s*(\d+)'), ('inv', r'IPcache Invalid Request:\s*(\d+)')]:
        m = re.search(pat, t)
        out[k] = int(m.group(1)) if m else -1
    return out, t

def connect(host, tgt='example.com:443', to=8):
    try:
        s = socket.create_connection((IP, 80), timeout=5); s.settimeout(to)
        s.sendall(('CONNECT %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: x\r\n\r\n' % (tgt, host)).encode())
        d = b''
        while True:
            try: x = s.recv(4096)
            except socket.timeout: break
            if not x: break
            d += x
            if b'\r\n\r\n' in d: break
        s.close()
        return d.split(b'\r\n')[0].decode('latin1')
    except Exception as e:
        return 'ERR ' + str(e)[:40]

def diff(a, b):
    return {k: a[k] - b[k] for k in a}

s0, _ = stats()
s1, _ = stats()
print('NOISE(two stats in row)', diff(s1, s0))

for i in range(3):
    connect('1.2.3.4')
s2, t2 = stats()
print('AFTER_3x_1.2.3.4', diff(s2, s1))

rnd = 'zzq' + str(int(time.time()))
connect(rnd)
s3, t3 = stats()
print('AFTER_RANDOM', rnd, diff(s3, s2))

connect('1.2.3.4')
s4, t4 = stats()
print('AFTER_1x_1.2.3.4', diff(s4, s3))

for needle in ['1.2.3.4', rnd]:
    hits = [l.strip() for l in t4.split('\n') if needle in l]
    print('ENTRY', needle, len(hits), hits[:3])
print('DONE')
