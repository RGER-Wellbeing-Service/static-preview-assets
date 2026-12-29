#!/usr/bin/env python3
# i32574 probe7: map internal *.wb.rewardgateway.com ALB IPs via Host header + DNS
import socket, ssl, re

NAMES = ['assets.wb.rewardgateway.com', 'admin.wb.rewardgateway.com', 'console.wb.rewardgateway.com',
         'link.wb.rewardgateway.com', 'partner.wb.rewardgateway.com', 'snapshot-api.wb.rewardgateway.com',
         'live.wb.rewardgateway.com', 'app.wb.rewardgateway.com', 'auth.wb.rewardgateway.com',
         'ssh-ca.wb.rewardgateway.com', 'bless.wb.rewardgateway.com', 'rewardgateway.com',
         'wellbeing.wb.rewardgateway.com', 'api.wb.rewardgateway.com', 'www.wb.rewardgateway.com',
         'staging.wb.rewardgateway.com', 'dev.wb.rewardgateway.com', 'qa.wb.rewardgateway.com']

IPS = ['10.32.11.93', '10.32.21.69', '10.32.31.219', '10.32.31.228', '10.32.11.73', '10.32.21.236']

def dns(n):
    try:
        return ','.join(sorted(set(a[4][0] for a in socket.getaddrinfo(n, 443))))
    except Exception as e:
        return 'ERR %s' % str(e)[:40]

def get(ip, host, path='/'):
    try:
        ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
        raw = socket.create_connection((ip, 443), 3)
        raw.settimeout(4)
        s = ctx.wrap_socket(raw, server_hostname=host)
        s.sendall(('GET %s HTTP/1.0\r\nHost: %s\r\nUser-Agent: curl/8\r\nConnection: close\r\n\r\n' % (path, host)).encode())
        b = b''
        while len(b) < 1500:
            d = s.recv(4096)
            if not d: break
            b += d
        s.close()
        t = b.decode('utf8', 'replace')
        st = t.split('\r\n', 1)[0].strip()[:40]
        loc = re.search(r'^Location:\s*(.+)$', t, re.I | re.M)
        ti = re.search(r'<title[^>]*>(.*?)</title>', t, re.I | re.S)
        return '%s loc=%s ti=%s len=%d' % (st, (loc.group(1).strip()[:60] if loc else ''), (ti.group(1).strip()[:40] if ti else ''), len(b))
    except Exception as e:
        return 'ERR %r' % (e,)

def main():
    print('== PROBE7 t=%d' % int(__import__('time').time()), flush=True)
    for n in NAMES:
        print('DNS %s -> %s' % (n, dns(n)), flush=True)
    for ip in IPS:
        outs = []
        for n in NAMES[:14]:
            r = get(ip, n, '/')
            st = r.split(' ')[0]
            if '404' not in r and 'ERR' not in r:
                outs.append('%s:%s' % (n.split('.')[0], r[:130]))
        print('ALB %s :: %s' % (ip, (' || '.join(outs))[:1500]), flush=True)
    print('DONE', flush=True)

if __name__ == '__main__':
    main()
