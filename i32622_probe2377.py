#!/usr/bin/env python3
import socket, ssl
s = socket.socket(); s.settimeout(4)
try:
    s.connect(('10.32.171.75', 2377))
    print('2377 connected, sending nothing, recv...')
    try:
        b = s.recv(64); print('recv', repr(b))
    except Exception as e:
        print('recv err', repr(e)[:80])
finally:
    s.close()
# tls handshake attempt
try:
    raw = socket.create_connection(('10.32.171.75', 2377), 4)
    ctx = ssl._create_unverified_context()
    t = ctx.wrap_socket(raw, server_hostname='10.32.171.75')
    print('TLS OK', t.version(), t.getpeercert(binary_form=False))
except Exception as e:
    print('TLS ERR', repr(e)[:120])
for h in ['10.32.171.75','10.32.177.66','10.32.162.18']:
    try:
        s = socket.create_connection((h, 88), 3); s.settimeout(3)
        s.sendall(('GET / HTTP/1.0\r\nHost: %s\r\n\r\n' % h).encode())
        b = s.recv(300)
        print('88', h, repr(b[:200]))
        s.close()
    except Exception as e:
        print('88', h, 'ERR', repr(e)[:80])
