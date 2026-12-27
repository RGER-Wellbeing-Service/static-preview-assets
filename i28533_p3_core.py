import socket, ssl, time, subprocess

def sh(c, t=25):
    try:
        return subprocess.run(c, shell=True, capture_output=True, text=True, timeout=t)
    except Exception as e:
        return 'ERR' + repr(e)

CORE = 'rg-pma.production.core.rg-cdn.net'
IP0 = '52.49.32.208'

print('CURL1')
r = sh("curl -svk --max-time 8 --resolve %s:443:%s https://%s/ 2>&1 | tail -12" % (CORE, IP0, CORE), 20)
print((r.stdout or '')[:600].replace('\n', ' | '))

print('CURL2')
r = sh("curl -sv --max-time 8 --resolve %s:80:%s http://%s/ 2>&1 | tail -12" % (CORE, IP0, CORE), 20)
print((r.stdout or '')[:600].replace('\n', ' | '))

# sequential raw TLS with long timeout
cs = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); cs.check_hostname = False; cs.verify_mode = ssl.CERT_NONE
for p in (443, 8443):
    t0 = time.time()
    try:
        s = socket.create_connection((IP0, p), timeout=5)
        print('conn', p, 'peer', s.getpeername(), 'local', s.getsockname(), '%.2fs' % (time.time() - t0))
        s.settimeout(10)
        ss = cs.wrap_socket(s, server_hostname=CORE)
        print('TLS', p, 'OK', ss.version(), '%.1fs' % (time.time() - t0))
        ss.close()
    except Exception as e:
        print('TLS', p, 'ERR', type(e).__name__, str(e)[:60], '%.1fs' % (time.time() - t0))

# raw send tiny bytes on 80, 443, 8443 and observe
for p in (80, 443, 8443):
    t0 = time.time()
    try:
        s = socket.create_connection((IP0, p), timeout=5)
        s.settimeout(6)
        s.sendall(b'X\n')
        try:
            d = s.recv(500)
            print('RAW', p, 'recv', repr(d[:80]), '%.1fs' % (time.time() - t0))
        except Exception as e:
            print('RAW', p, 'recvERR', type(e).__name__, str(e)[:50], '%.1fs' % (time.time() - t0))
        s.close()
    except Exception as e:
        print('RAW', p, 'ERR', type(e).__name__, str(e)[:50])

# PROXY protocol prefixed TLS
t0 = time.time()
try:
    s = socket.create_connection((IP0, 443), timeout=5)
    s.settimeout(6)
    s.sendall(b'PROXY TCP4 52.48.250.174 52.49.32.208 12345 443\r\n')
    ss = cs.wrap_socket(s, server_hostname=CORE)
    print('PROXYTLS OK', ss.version(), '%.1fs' % (time.time() - t0))
    ss.close()
except Exception as e:
    print('PROXYTLS ERR', type(e).__name__, str(e)[:60], '%.1fs' % (time.time() - t0))
print('DONE')
