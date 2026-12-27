import socket, time

def raw(ip, port, payload, timeout=5, cap=20000):
    try:
        s = socket.create_connection((ip, port), 4)
        s.settimeout(timeout)
        s.sendall(payload)
        d = b''
        while len(d) < cap:
            try:
                c = s.recv(8192)
            except socket.timeout:
                break
            if not c:
                break
            d += c
        s.close()
        h, _, b = d.partition(b'\r\n\r\n')
        ls = h.split(b'\r\n')
        st = ls[0].decode('latin1', 'replace') if ls else ''
        return st, b
    except Exception as e:
        return 'ERR ' + repr(e)[:40], b''

def co(action, host='localhost'):
    req = ('GET cache_object://%s/%s HTTP/1.1\r\nHost: %s\r\nUser-Agent: curl/7.88\r\nAccept: */*\r\nConnection: close\r\n\r\n' % (host, action, host)).encode()
    return raw('3.33.252.102', 80, req, timeout=5)

def dechunk(b):
    t = b.decode('latin1', 'replace')
    # strip simple leading hex chunk sizes
    out = []
    i = 0
    while i < len(t):
        j = t.find('\r\n', i)
        if j < 0:
            out.append(t[i:]); break
        hx = t[i:j].strip()
        try:
            n = int(hx, 16)
        except Exception:
            out.append(t[i:]); break
        out.append(t[j + 2: j + 2 + n])
        i = j + 2 + n + 2
    return ''.join(out)

def flat(t):
    return t.replace('\r', '').replace('\n', ' | ')

print('== T1 transparent squid info ==', flush=True)
st, b = co('info')
t = dechunk(b)
print('INFO', st[:16], len(t), flat(t)[:640], flush=True)

print('== T2 server_list / peer_select / menu ==', flush=True)
for a in ['server_list', 'peer_select', 'menu']:
    st, b = co(a)
    t = dechunk(b)
    print('M', a, st[:16], len(t), flat(t)[:260], flush=True)

print('== T3 ipcache ==', flush=True)
st, b = co('ipcache')
t = dechunk(b)
print('IPC', st[:16], len(t), flat(t)[:800], flush=True)

print('== T4 client_list / counters ==', flush=True)
for a in ['client_list', 'counters']:
    st, b = co(a)
    t = dechunk(b)
    print('M', a, st[:16], len(t), flat(t)[:330], flush=True)

print('== T5 active_requests / fqdncache ==', flush=True)
for a in ['active_requests', 'fqdncache']:
    st, b = co(a)
    t = dechunk(b)
    print('M', a, st[:16], len(t), flat(t)[:300], flush=True)

print('== T6 compare with NLB cached sq2 info ==', flush=True)
try:
    tt = open('/tmp/i26167_sq2.json', 'rb').read().decode('latin1')
    i = tt.find('Squid Object Cache')
    print('SQ2INFO', flat(tt[i:i + 700])[:640], flush=True)
except Exception as e:
    print('SQ2ERR', repr(e)[:60], flush=True)
try:
    import json
    d = json.load(open('/tmp/i26167_sq3.json'))
    P = d.get('P', d)
    e = P.get('mgr_peer_select')
    if e:
        print('SQ3PEER', flat(e.get('txt', ''))[:400], flush=True)
except Exception as e:
    print('SQ3ERR', repr(e)[:60], flush=True)
print('END', flush=True)
