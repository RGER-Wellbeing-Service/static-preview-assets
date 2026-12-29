#!/usr/bin/env python3
# i32574 probe4: determine if container egress goes through squid; dump more manager pages
import socket, re, time, os, subprocess

PRIMARY = '10.31.169.148'

def mgr(what, timeout=8, maxread=800000):
    try:
        s = socket.create_connection((PRIMARY, 80), timeout=3)
        s.settimeout(timeout)
        s.sendall(('GET cache_object://localhost/%s HTTP/1.1\r\nHost: localhost\r\nUser-Agent: Mozilla/5.0\r\nConnection: close\r\n\r\n' % what).encode())
        d = b''
        while True:
            x = s.recv(65536)
            if not x: break
            d += x
            if len(d) > maxread: break
        s.close()
        return d
    except Exception as e:
        return ('ERR %r' % e).encode()

def fl(d):
    return d.split(b'\r\n', 1)[0][:80].decode('latin1', 'replace')

def body(d):
    i = d.find(b'\r\n\r\n')
    return (d[i + 4:] if i >= 0 else d).decode('utf8', 'replace')

def main():
    print('== PROBE4 t=%d' % int(time.time()), flush=True)
    # 0. container config hints
    for p in ['/etc/environment', '/etc/hosts', '/etc/resolv.conf']:
        try:
            print('FILE', p, '::', open(p).read().replace('\n', ' | ')[:200], flush=True)
        except Exception as e:
            pass
    try:
        print('ROUTE:', subprocess.check_output(['sh', '-c', 'ip route 2>/dev/null | head -3']).decode().replace('\n', ' | ')[:200], flush=True)
        print('RC:', subprocess.check_output(['sh', '-c', 'cat /etc/apt/apt.conf.d/*proxy* 2>/dev/null | head -3']).decode().replace('\n', ' ')[:200], flush=True)
    except Exception as e:
        print('CMDRERR', repr(e)[:100], flush=True)

    # 1. fqdncache: does it contain domains only our container fetches?
    d = mgr('fqdncache', timeout=12)
    t = body(d)
    tests = ['github', 'webhook', 'catbox', 'thumbor', 'ipify', 'udealproxy', 'googleapis', 'amazonaws', 'currys', 'storedvalue']
    lines = t.split('\n')
    for w in tests:
        hits = [x.strip() for x in lines if w in x.lower()]
        print('FQ %s n=%d %s' % (w, len(hits), (hits[0][:110] if hits else '')), flush=True)
    # list unique non-storedvalue interesting hosts sample
    sv = [x.split()[-1] for x in lines if 'storedvalue' in x.lower() and x.split()]
    print('FQ_SV_NAMES:', ','.join(sorted(set(sv)))[:600], flush=True)

    # 2. 5min full
    d = mgr('5min', timeout=8)
    t = body(d)
    print('== 5MIN %s len=%d' % (fl(d), len(t)), flush=True)
    print(re.sub(r'\s+', ' ', t)[:1200], flush=True)

    # 3. other pages
    for pg in ['http_headers', 'cached_ssl_cert', 'external_acl', 'username_cache', 'forward', 'peer_select', 'service_times', 'idns', 'asndb', 'sourcehash', 'userhash', 'carp']:
        d = mgr(pg, timeout=8)
        t = body(d)
        print('PG %s %s len=%d: %s' % (pg, fl(d), len(t), re.sub(r'\s+', ' ', t[:200])), flush=True)

    # 4. ipcache sample
    d = mgr('ipcache', timeout=10)
    t = body(d)
    print('IPCACHE %s len=%d: %s' % (fl(d), len(t), re.sub(r'\s+', ' ', t[:500])), flush=True)

    print('DONE', flush=True)

if __name__ == '__main__':
    main()
