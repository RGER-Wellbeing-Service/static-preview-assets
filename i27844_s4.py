import socket, ssl, time

def conn(ip, port, req, tls=False, sni=None, timeout=4):
    t0 = time.time()
    try:
        s = socket.create_connection((ip, port), timeout=5)
        s.settimeout(timeout)
        if tls:
            ctx = ssl._create_unverified_context()
            s = ctx.wrap_socket(s, server_hostname=sni or 'example.com')
        s.sendall(req)
        d = b''
        while len(d) < 400:
            try:
                c = s.recv(400)
            except socket.timeout:
                break
            if not c: break
            d += c
        s.close()
        return round(time.time() - t0, 1), d[:200].decode('latin1', 'replace').replace('\r\n', '|')
    except Exception as e:
        return round(time.time() - t0, 1), 'ERR ' + repr(e)[:60]

def cr(host, port=443):
    return ('CONNECT %s:%d HTTP/1.1\r\nHost: %s\r\nUser-Agent: curl/7.88\r\n\r\n' % (host, port, host)).encode()

NIP = '10.31.169.148'
print('== CONNECT over NLB ports ==', flush=True)
for port, tls in [(80, False), (443, False), (443, True), (8443, False), (8443, True), (9443, False), (9443, True)]:
    sni = 'example.com' if tls else None
    print('p%d tls=%s' % (port, tls), conn(NIP, port, cr('checkip.amazonaws.com'), tls=tls, sni=sni), flush=True)

print('== other NLB IPs :443 CONNECT plain ==', flush=True)
for ip in ['10.31.221.97', '10.31.242.36']:
    print(ip, conn(ip, 443, cr('checkip.amazonaws.com'), tls=False), flush=True)

print('== SVS 443 direct baseline (TLS) ==', flush=True)
import http.client
for h in ['webservices.storedvalue.com', 'svc.storedvalue.com']:
    try:
        ctx = ssl._create_unverified_context(); c = http.client.HTTPSConnection(h, 443, timeout=6, context=ctx)
        c.request('GET', '/', headers={'User-Agent': 'curl/7.88'}); r = c.getresponse()
        print(h, r.status, r.getheader('server'), r.read(80)[:60], flush=True)
    except Exception as e:
        print(h, 'ERR', repr(e)[:60], flush=True)
print('END', flush=True)
