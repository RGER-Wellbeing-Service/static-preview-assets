import socket, urllib.request, base64, json, time

def line(s):
    b = b''
    while not b.endswith(b'\r\n'):
        c = s.recv(4096)
        if not c: break
        b += c
    return b

def proto(port, pwd, tag=''):
    try:
        s = socket.create_connection(('172.16.1.19', port), timeout=5)
        g = line(s)
        print('P%d%s greet %s' % (port, tag, g[:120]))
        h = {'hostname': 'probe', 'wid': 'w1', 'pid': 1, 'labels': [], 'v': 2}
        if pwd: h['pwd'] = pwd
        s.sendall(('HELLO ' + json.dumps(h) + '\r\n').encode())
        print('P%d%s hello %s' % (port, tag, line(s)[:200]))
        s.sendall(b'INFO\r\n')
        r = line(s)
        print('P%d%s info %s' % (port, tag, r[:500]))
        s.close()
    except Exception as e:
        print('P%d%s ERR %r' % (port, tag, e))

proto(7419, '3fRS9DBGz6kN0YQ1ik33', 'a')
proto(7419, None, 'b')

def get(url, hdr=None):
    try:
        req = urllib.request.Request(url, headers=hdr or {})
        r = urllib.request.urlopen(req, timeout=6)
        b = r.read(30000).decode('utf-8', 'replace')
        return r.status, b
    except Exception as e:
        return 0, str(e)[:150]

for port in [7420, 7419]:
    for p in ['/stats', '/queues', '/']:
        u = 'http://172.16.1.19:%d%s' % (port, p)
        st, b = get(u)
        print('WEB', u[17:], st, len(b), b[:120].replace('\n', ' '))
tot = base64.b64encode(b'faktory:3fRS9DBGz6kN0YQ1ik33').decode()
st, b = get('http://172.16.1.19:7420/stats', {'Authorization': 'Basic ' + tot})
print('WEBAUTH', st, len(b), b[:500].replace('\n', ' '))
# also test other nearby ports
for port in [7419, 7420, 7421, 7422, 7430]:
    try:
        s = socket.create_connection(('172.16.1.19', port), timeout=3)
        s.close(); print('OPEN', port)
    except Exception as e:
        print('CLOSED', port, type(e).__name__)
