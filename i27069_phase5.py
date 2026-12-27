import socket, ssl, re, json, sys
from collections import Counter

def enc(*parts):
    o = b'*%d\r\n' % len(parts)
    for p in parts:
        if isinstance(p, str): p = p.encode()
        elif isinstance(p, int): p = str(p).encode()
        o += b'$%d\r\n' % len(p) + p + b'\r\n'
    return o

class R:
    def __init__(self, host, port, use_tls=False, sni=None, tmo=10):
        s = socket.create_connection((host, port), tmo)
        if use_tls:
            ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
            s = ctx.wrap_socket(s, server_hostname=sni or host)
        s.settimeout(tmo); self.s = s; self.f = s.makefile('rb')
    def cmd(self, *parts):
        try:
            self.s.sendall(enc(*parts)); return self.rd()
        except Exception as e:
            return 'ERR ' + repr(e)
    def rd(self):
        try: line = self.f.readline()
        except Exception as e: return 'ERR ' + repr(e)
        if not line: return 'EOF'
        t = line[:1]; rest = line[1:].strip()
        if t == b'+': return rest.decode('utf8','replace')
        if t == b'-': return 'ERR:' + rest.decode('utf8','replace')
        if t == b':': return int(rest)
        if t == b'$':
            n = int(rest)
            if n < 0: return None
            return self.f.read(n+2)[:n]
        if t == b'*':
            n = int(rest)
            if n < 0: return None
            return [self.rd() for _ in range(n)]
        return line
    def close(self):
        try: self.f.close(); self.s.close()
        except: pass

def s2(x, n=400):
    if isinstance(x, bytes): x = x.decode('utf8','replace')
    elif isinstance(x, list): x = '[%s]' % ', '.join(s2(i, 200) for i in x[:40])
    else: x = str(x)
    return x.replace('\r',' ').replace('\n',' | ')[:n]

def scanall(r):
    ks=[]; cur='0'
    for _ in range(400):
        res = r.cmd('SCAN', cur, 'COUNT', '2000')
        if isinstance(res, list) and len(res)==2:
            cur = res[0].decode() if isinstance(res[0], bytes) else str(res[0])
            ks.extend(res[1] or [])
        else: break
        if cur == '0': break
    return [k.decode('utf8','replace') if isinstance(k,bytes) else str(k) for k in ks]

H = 'wellbeing-production-redis-ao6koj.serverless.euw1.cache.amazonaws.com'
IPS = ['10.32.161.226','10.32.177.27','10.32.180.79','10.32.201.33','10.32.205.205','10.32.220.63','10.32.224.202','10.32.228.73','10.32.247.85']

# Dump non-sqs keys from node0 (all nodes replicated same dataset per prior check)
x = R(IPS[0], 6379, use_tls=True, sni=H)
ks = scanall(x)
non = sorted(k for k in ks if not k.startswith('sqs:dedup:'))
out = []
for k in non:
    t = s2(x.cmd('TYPE', k), 20)
    ttl = x.cmd('TTL', k)
    if t == 'string':
        vv = x.cmd('GET', k)
        v = vv.decode('utf8','replace') if isinstance(vv, bytes) else str(vv)
    elif t == 'hash':
        v = s2(x.cmd('HGETALL', k), 2000)
    elif t == 'set':
        v = s2(x.cmd('SMEMBERS', k), 2000)
    elif t == 'list':
        v = s2(x.cmd('LRANGE', k, 0, 20), 2000)
    elif t == 'zset':
        v = s2(x.cmd('ZRANGE', k, 0, 20, 'WITHSCORES'), 2000)
    else:
        v = s2(x.cmd('DUMP', k), 2000)
    out.append({'k': k, 't': t, 'ttl': ttl, 'v': v})
x.close()
open('/tmp/i27069_keys.json', 'w').write(json.dumps(out))
print('DUMPED n=%d bytes=%d' % (len(out), len(json.dumps(out))))
# print overview
start = int(sys.argv[1]) if len(sys.argv) > 1 else 0
count = int(sys.argv[2]) if len(sys.argv) > 2 else len(out)
for o in out[start:start+count]:
    v = o['v']
    print('K %s | %s | ttl=%s | len=%d | %s' % (o['k'][:100], o['t'], o['ttl'], len(v), v[:180].replace('\n',' ')))
print('END_RANGE', start, start+count)
