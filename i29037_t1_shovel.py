import socket, time, ssl, threading

IP = '52.49.32.208'
ME = '10.32.169.237'

def mgr(what, timeout=8, maxread=200000):
    try:
        s = socket.create_connection((IP, 80), timeout=4)
        s.settimeout(timeout)
        s.sendall(('GET cache_object://localhost/%s HTTP/1.1\r\nHost: localhost\r\nUser-Agent: Mozilla/5.0\r\nConnection: close\r\n\r\n' % what).encode())
        d = b''
        while True:
            try:
                x = s.recv(65536)
            except socket.timeout:
                break
            if not x:
                break
            d += x
            if len(d) > maxread:
                break
        s.close()
        return d.split(b'\r\n\r\n', 1)[1] if b'\r\n\r\n' in d else d
    except Exception as e:
        return ('ERR %s %s' % (type(e).__name__, str(e)[:60])).encode()

def client_hello(sni):
    ctx = ssl.create_default_context()
    inb = ssl.MemoryBIO()
    outb = ssl.MemoryBIO()
    obj = ctx.wrap_bio(inb, outb, server_hostname=sni)
    try:
        obj.do_handshake()
    except ssl.SSLWantReadError:
        pass
    except Exception:
        pass
    return outb.read()

def probe(name, ip, head, delay, payload, wait):
    t0 = time.time()
    try:
        s = socket.create_connection((ip, 80), timeout=4)
        s.settimeout(wait)
        s.sendall(head)
        if delay is not None:
            time.sleep(delay)
        if payload:
            s.sendall(payload)
        d = b''
        while True:
            try:
                x = s.recv(65536)
            except socket.timeout:
                d += b'<TIMEOUT>'
                break
            if not x:
                d += b'<EOF>'
                break
            d += x
            if len(d) > 3000:
                break
        s.close()
        print('==== %s %.1fs len=%d' % (name, time.time() - t0, len(d)))
        print(repr(d[:400]))
    except Exception as e:
        print('==== %s ERR %s %s %.1fs' % (name, type(e).__name__, str(e)[:80], time.time() - t0))

# ---------- listener to detect if squid connects to our target ----------
lst = {'conns': []}
def listener(port):
    try:
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(('0.0.0.0', port))
        srv.listen(8)
        srv.settimeout(1.0)
        print('LISTEN ok on', port)
        end = time.time() + 50
        while time.time() < end:
            try:
                c, a = srv.accept()
                lst['conns'].append(a)
                print('ACCEPT', a)
                try:
                    c.settimeout(2)
                    data = c.recv(200)
                    print('ACCEPT data', repr(data[:80]))
                    c.sendall(b'LISTENER-HELLO\r\n')
                except Exception as e:
                    print('ACC ERR', repr(e)[:60])
                c.close()
            except socket.timeout:
                continue
        srv.close()
    except Exception as e:
        print('LISTEN ERR', repr(e)[:120])

th = threading.Thread(target=listener, args=(443,), daemon=True)
th.start()
time.sleep(0.5)

# ---------- 1) does no-Host CONNECT to our own listener actually connect? ----------
probe('nohost-connect-me443', IP, b'CONNECT %s:443 HTTP/1.1\r\n\r\n' % ME.encode(), 0.0, b'', 6)
print('LISTENER conns so far:', lst['conns'])

# ---------- 2) no-Host CONNECT example.com:443 + immediate TLS ClientHello ----------
probe('nohost-ex443+CH', IP, b'CONNECT example.com:443 HTTP/1.1\r\n\r\n', 0.2,
      client_hello('example.com'), 12)

# ---------- 3) no-Host CONNECT example.com:443 + plaintext HTTP GET ----------
probe('nohost-ex443+GET', IP, b'CONNECT example.com:443 HTTP/1.1\r\n\r\n', 0.2,
      b'GET / HTTP/1.1\r\nHost: example.com\r\nConnection: close\r\n\r\n', 12)

# ---------- 4) Host present (numeric) + immediate ClientHello ----------
probe('host-ip-443+CH', IP,
      b'CONNECT example.com:443 HTTP/1.1\r\nHost: 52.49.32.208\r\n\r\n', 0.2,
      client_hello('example.com'), 10)

# ---------- 5) Host = rg-pma name (resolves to local 52.49.32.208?) ----------
probe('host-rg-443+CH', IP,
      b'CONNECT example.com:443 HTTP/1.1\r\nHost: rg-pma.production.core.rg-cdn.net\r\n\r\n', 0.2,
      client_hello('example.com'), 10)

# ---------- 6) ipcache lookups ----------
ipc = mgr('ipcache', 8)
try:
    txt = ipc.decode('utf8', 'replace')
except Exception:
    txt = ''
lines = [l for l in txt.split('\n') if 'rg-pma' in l or 'example' in l or 'storedvalue' in l]
print('IPCACHE len=%d hits=%d' % (len(ipc), len(lines)))
for l in lines[:20]:
    print('IPC', l[:200])

print('LISTENER conns final:', lst['conns'])
print('DONE')
