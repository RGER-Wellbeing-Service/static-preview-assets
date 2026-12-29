#!/usr/bin/env python3
# i32574: broad port scan + HTTP fingerprint of all squid client_list hosts (from thumbor.wb container)
import socket, ssl, re, time, concurrent.futures

CLIENTS = ['10.32.175.64', '10.32.250.179', '10.32.189.18', '10.32.171.75', '10.32.222.4',
           '10.32.21.234', '10.32.198.72', '10.32.222.9', '10.32.229.80', '10.32.238.22',
           '10.32.195.168', '10.32.183.219', '10.32.200.156', '10.32.177.66', '10.32.166.166',
           '10.32.162.122', '10.32.245.127', '10.32.162.18', '10.32.169.237', '10.32.178.203',
           '10.32.236.248', '10.32.11.174']

PORTS = [21, 22, 80, 443, 3000, 3001, 4000, 5000, 5001, 5050, 5432, 6379, 8000, 8001, 8008,
         8080, 8081, 8088, 8181, 8443, 8888, 8889, 9000, 9001, 9090, 9091, 9092, 9200, 11211,
         27017, 3306, 5672, 8158, 7050, 6060, 7001, 7002, 8500, 8501, 5500, 4433, 9443, 8009,
         7070, 2375, 2376, 10000, 50000, 50051, 50052, 15672, 15000]

def conn(ip, p, t=1.0):
    s = socket.socket(); s.settimeout(t)
    try:
        r = s.connect_ex((ip, p))
        return r == 0
    except Exception:
        return False
    finally:
        s.close()

def httpfp(ip, p):
    try:
        raw = socket.create_connection((ip, p), 2.5)
        raw.settimeout(2.5)
        if p in (443, 8443, 9443, 4433):
            ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
            s = ctx.wrap_socket(raw, server_hostname=ip)
        else:
            s = raw
        s.sendall(('GET / HTTP/1.0\r\nHost: %s\r\nUser-Agent: curl/8\r\nAccept: */*\r\nConnection: close\r\n\r\n' % ip).encode())
        b = b''
        while len(b) < 1600:
            d = s.recv(4096)
            if not d: break
            b += d
        s.close()
        t = b.decode('utf8', 'replace')
        st = t.split('\r\n', 1)[0].strip()[:50]
        si = t.find('\r\n\r\n'); body = t[si+4:si+4+120].replace('\n',' ').replace('\r',' ') if si >= 0 else ''
        m = re.search(r'<title[^>]*>(.*?)</title>', t, re.I|re.S); ti = (m.group(1).strip()[:40] if m else '')
        sv = re.search(r'^Server:\s*(.+)$', t, re.I|re.M); sv = (sv.group(1).strip()[:40] if sv else '')
        return 'st=[%s] srv=[%s] ti=[%s] body=[%s]' % (st, sv, ti, body[:80])
    except Exception as e:
        return 'ERR %r' % (e,)

def main():
    t0 = time.time()
    opens = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=250) as ex:
        futs = {}
        for ip in CLIENTS:
            for p in PORTS:
                futs[ex.submit(conn, ip, p)] = (ip, p)
        for f in concurrent.futures.as_completed(futs):
            ip, p = futs[f]
            try:
                ok = f.result()
            except Exception:
                ok = False
            if ok:
                opens.setdefault(ip, []).append(p)
    print('== SCANCLIENTS t=%.1f hosts=%d opens=%d' % (time.time()-t0, len(CLIENTS), sum(len(v) for v in opens.values())), flush=True)
    for ip in CLIENTS:
        if ip in opens:
            print('H %s %s' % (ip, ','.join(str(p) for p in sorted(opens[ip]))), flush=True)
    print('-- FP --', flush=True)
    for ip in CLIENTS:
        for p in sorted(opens.get(ip, [])):
            if p in (21, 22, 5432, 6379, 3306, 11211, 27017, 5672, 9200, 8158, 2375, 2376, 9092, 15672):
                continue
            print('FP %s %d %s' % (ip, p, httpfp(ip, p)), flush=True)
    print('DONE', flush=True)

if __name__ == '__main__':
    main()
