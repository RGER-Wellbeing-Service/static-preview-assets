#!/usr/bin/env python3
# i32574 probe6: PTR lookup clients; TLS cert SAN for 443 hosts; Go service path probes
import socket, ssl, re, subprocess

CLIENTS = ['10.32.175.64', '10.32.250.179', '10.32.189.18', '10.32.171.75', '10.32.222.4',
           '10.32.21.234', '10.32.198.72', '10.32.222.9', '10.32.229.80', '10.32.238.22',
           '10.32.195.168', '10.32.183.219', '10.32.200.156', '10.32.177.66', '10.32.166.166',
           '10.32.162.122', '10.32.245.127', '10.32.162.18', '10.32.169.237', '10.32.178.203',
           '10.32.236.248', '10.32.11.174', '10.32.160.89', '10.32.214.194', '10.32.233.70']

TLS_HOSTS = ['10.32.11.73', '10.32.11.93', '10.32.21.69', '10.32.21.236', '10.32.31.219',
             '10.32.31.228', '10.32.169.47', '10.32.213.201', '10.32.252.196', '10.32.250.179']

GO_HOSTS = ['10.32.171.75', '10.32.200.156', '10.32.236.248', '10.32.160.89', '10.32.214.194', '10.32.233.70']

def san_parse(der):
    out = []
    i = 0
    while True:
        i = der.find(b'\x06\x03\x55\x1d\x11', i)
        if i < 0:
            break
        j = i + 5
        if j < len(der) and der[j] == 0x04:
            j += 1
            if der[j] & 0x80:
                n = der[j] & 0x7f
                j += 1
                ln = int.from_bytes(der[j:j+n], 'big'); j += n
            else:
                ln = der[j]; j += 1
            blk = der[j:j+ln]
            k = 0
            while k < len(blk):
                if blk[k] == 0x82:
                    L = blk[k+1]
                    out.append(blk[k+2:k+2+L].decode('latin1', 'replace'))
                    k += 2 + L
                elif blk[k] == 0x87:  # IP
                    L = blk[k+1]
                    out.append('IP:' + '.'.join(str(x) for x in blk[k+2:k+2+L]))
                    k += 2 + L
                else:
                    k += 1
        i = j
    return out

def tls_info(ip):
    try:
        ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
        s = socket.create_connection((ip, 443), 3)
        ss = ctx.wrap_socket(s, server_hostname=ip)
        der = ss.getpeercert(binary_form=True)
        ss.close()
        sans = san_parse(der)
        # CN fallback: find commonName oid 550403
        cn = ''
        m = re.search(rb'\x06\x03\x55\x04\x03\x0c(.)', der)
        if m:
            L = m.group(1)[0]
            cn = der[m.end():m.end()+L].decode('latin1', 'replace')
        return 'SAN=%s CN=%s' % (','.join(sans)[:200], cn[:60])
    except Exception as e:
        return 'ERR %r' % (e,)

def http_get(ip, path, host=None, tls=False, t=3):
    try:
        raw = socket.create_connection((ip, 443 if tls else 80), t)
        raw.settimeout(t)
        if tls:
            ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
            s = ctx.wrap_socket(raw, server_hostname=(host or ip))
        else:
            s = raw
        s.sendall(('GET %s HTTP/1.0\r\nHost: %s\r\nUser-Agent: curl/8\r\nConnection: close\r\n\r\n' % (path, host or ip)).encode())
        b = b''
        while len(b) < 800:
            d = s.recv(4096)
            if not d: break
            b += d
        s.close()
        t = b.decode('utf8', 'replace')
        st = t.split('\r\n', 1)[0].strip()[:40]
        si = t.find('\r\n\r\n'); body = t[si+4:si+4+100].replace('\n',' ').replace('\r',' ') if si >= 0 else ''
        return '%s | %s' % (st, body[:80])
    except Exception as e:
        return 'ERR %r' % (e,)

def main():
    print('== PROBE6', flush=True)
    print('-- PTR --', flush=True)
    for ip in CLIENTS:
        try:
            n = socket.gethostbyaddr(ip)
            print('PTR %s -> %s %s' % (ip, n[0], ','.join(n[1])[:60]), flush=True)
        except Exception as e:
            print('PTR %s - %s' % (ip, str(e)[:40]), flush=True)

    print('-- TLS --', flush=True)
    for ip in TLS_HOSTS:
        print('TLS %s %s' % (ip, tls_info(ip)[:230]), flush=True)

    print('-- GO PATHS --', flush=True)
    paths = ['/health', '/healthz', '/metrics', '/version', '/swagger.json', '/openapi.json', '/api', '/status', '/ping']
    for ip in GO_HOSTS:
        res = []
        for p in paths:
            r = http_get(ip, p)
            if '404' not in r.split('|')[0]:
                res.append('%s => %s' % (p, r[:70]))
        print('GO %s %s' % (ip, ' ;; '.join(res)[:400] if res else 'all404'), flush=True)

    print('DONE', flush=True)

if __name__ == '__main__':
    main()
