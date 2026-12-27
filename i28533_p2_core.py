import socket, ssl, time, subprocess
from concurrent.futures import ThreadPoolExecutor

def sh(c, t=15):
    try:
        return subprocess.run(c, shell=True, capture_output=True, text=True, timeout=t).stdout.strip()
    except Exception as e:
        return 'ERR' + type(e).__name__

CORE = 'rg-pma.production.core.rg-cdn.net'
IPS = ['52.49.32.208', '63.32.253.39', '52.211.245.58']

def cipline(ip, p, t=8):
    t0 = time.time()
    try:
        s = socket.create_connection((ip, p), timeout=t)
        dt = time.time() - t0
        s.settimeout(2)
        try:
            b = s.recv(200)
        except Exception:
            b = b''
        s.close()
        return 'C %s %d open %.2fs banner=%r' % (ip, p, dt, b[:60])
    except Exception as e:
        return 'C %s %d err %s %.1fs' % (ip, p, type(e).__name__, time.time() - t0)

def tls(ip, p, sni, t=8):
    t0 = time.time()
    try:
        cs = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); cs.check_hostname = False; cs.verify_mode = ssl.CERT_NONE
        s = socket.create_connection((ip, p), timeout=t)
        s.settimeout(t)
        if sni:
            s = cs.wrap_socket(s, server_hostname=sni)
        else:
            s = cs.wrap_socket(s)
        cert = s.getpeercert()
        r = 'TLS %s %d %s OK %.1fs %s %s subj=%s san=%s' % (ip, p, sni, time.time() - t0, s.version(), s.cipher()[0], str(cert.get('subject'))[:70], str(cert.get('subjectAltName'))[:90])
        s.close()
        return r
    except Exception as e:
        return 'TLS %s %d %s ERR %s %s %.1fs' % (ip, p, sni, type(e).__name__, str(e)[:60], time.time() - t0)

def http(ip, p, tlsflag, host, t=8):
    t0 = time.time()
    try:
        s = socket.create_connection((ip, p), timeout=t)
        s.settimeout(t)
        if tlsflag:
            cs = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); cs.check_hostname = False; cs.verify_mode = ssl.CERT_NONE
            s = cs.wrap_socket(s, server_hostname=host)
        s.sendall(('GET / HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\nConnection: close\r\n\r\n' % host).encode())
        d = b''
        while True:
            x = s.recv(4096)
            if not x: break
            d += x
            if len(d) > 3000: break
        s.close()
        return 'HTTP %s %d tls=%s host=%s => %s %.1fs' % (ip, p, tlsflag, host, d[:130].decode('latin1', 'replace').replace('\r', '|').replace('\n', '|'), time.time() - t0)
    except Exception as e:
        return 'HTTP %s %d tls=%s host=%s ERR %s %s %.1fs' % (ip, p, tlsflag, host, type(e).__name__, str(e)[:60], time.time() - t0)

jobs = []
for ip in IPS:
    for p in (80, 443, 8443):
        jobs.append((cipline, (ip, p)))
for ip in IPS:
    jobs.append((tls, (ip, 443, CORE)))
    jobs.append((tls, (ip, 443, 'rg-pma.production.aws.rewardgateway.net')))
    jobs.append((tls, (ip, 8443, CORE)))
    jobs.append((http, (ip, 80, False, CORE)))
    jobs.append((http, (ip, 443, True, CORE)))
    jobs.append((http, (ip, 8443, True, CORE)))
    jobs.append((http, (ip, 8443, False, CORE)))

out = [None] * len(jobs)
with ThreadPoolExecutor(max_workers=24) as ex:
    futs = {ex.submit(f, *a): i for i, (f, a) in enumerate(jobs)}
    for fu in futs:
        pass
    for fu, i in futs.items():
        try:
            out[i] = fu.result(timeout=40)
        except Exception as e:
            out[i] = 'JOBERR %s' % e
for l in out:
    print(l)

for ip in IPS:
    try:
        print('PTR', ip, socket.gethostbyaddr(ip)[0])
    except Exception as e:
        print('PTR', ip, 'ERR', type(e).__name__)
print('PIP', sh("timeout 20 pip3 install -q pymysql 2>&1|tail -1; python3 -c 'import pymysql;print(\"PMSQL-OK\")' 2>&1|tail -1", 30))
print('DONE')
