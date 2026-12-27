import socket, ssl, time, sys

def enc(*parts):
    o = b'*%d\r\n' % len(parts)
    for p in parts:
        if isinstance(p, str): p = p.encode()
        elif isinstance(p, int): p = str(p).encode()
        o += b'$%d\r\n' % len(p) + p + b'\r\n'
    return o

class R:
    def __init__(self, host, port, use_tls=False, sni=None, tmo=6):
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

def s2(x, n=300):
    if isinstance(x, bytes): x = x.decode('utf8','replace')
    elif isinstance(x, list): x = '[%s]' % ', '.join(s2(i, 50) for i in x[:20])
    else: x = str(x)
    return x.replace('\r',' ').replace('\n',' | ')[:n]

for ip, port in [('172.16.1.46',6379), ('172.16.1.40',6379)]:
    print('===== %s:%d =====' % (ip, port))
    try:
        r = R(ip, port)
        print('PING', s2(r.cmd('PING')))
        info = r.cmd('INFO')
        if isinstance(info, bytes):
            t = info.decode('utf8','replace')
            for k in ['redis_version','redis_git_sha1','redis_mode','os:','arch_bits','process_id','run_id','tcp_port','uptime_in_days','config_file','executable','connected_clients','role:','connected_slaves']:
                for l in t.split('\n'):
                    if l.startswith(k): print('INFO', l.strip()[:200]); break
        print('WHOAMI', s2(r.cmd('ACL','WHOAMI')))
        print('ACL_LIST', s2(r.cmd('ACL','LIST'), 900))
        print('ACL_GETUSER', s2(r.cmd('ACL','GETUSER','default'), 700))
        for k in ['dir','dbfilename','enable-module-command','protected-mode','requirepass','appendonly','save','maxmemory','maxmemory-policy','bind','port','replica-read-only']:
            print('CFG', k, '=', s2(r.cmd('CONFIG','GET',k), 200))
        print('MODULE_LIST', s2(r.cmd('MODULE','LIST'), 300))
        kmds = ['CONFIG','MODULE','REPLICAOF','SLAVEOF','SAVE','BGSAVE','BGREWRITEAOF','DEBUG','EVAL','FUNCTION','RESTORE','MIGRATE','CLIENT','MONITOR','KEYS','SCAN']
        for c in kmds:
            x = r.cmd('COMMAND','INFO',c)
            if isinstance(x, list) and x and isinstance(x[0], list):
                fl = [f.decode() if isinstance(f,bytes) else str(f) for f in (x[0][2] or [])]
                print('CMDI', c, 'arity', x[0][1], 'flags', ','.join(fl[:12]))
            else:
                print('CMDI', c, s2(x, 120))
        cl = r.cmd('CLIENT','LIST')
        if isinstance(cl, bytes):
            lines = cl.decode('utf8','replace').splitlines()
            print('CLIENTS n=%d' % len(lines))
            for ln in lines[:12]:
                print('  CL', ln[:200])
        print('ROLE', s2(r.cmd('ROLE'), 300))
        print('ACLCAT', s2(r.cmd('ACL','CAT'), 500))
        r.close()
    except Exception as e:
        print('CONN_ERR', repr(e)[:200])
print('DONE_PHASE1')
