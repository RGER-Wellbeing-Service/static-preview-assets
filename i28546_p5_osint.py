import socket, ssl, time, struct, random

RES = [l.split()[1] for l in open('/etc/resolv.conf') if l.startswith('nameserver')]

def enc_name(n):
    out = b''
    for lbl in n.strip('.').split('.'):
        b = lbl.encode(); out += bytes([len(b)]) + b
    return out + b'\x00'

def parse_name(buf, off):
    labels = []; jumped = False; orig = off
    while True:
        l = buf[off]
        if l == 0:
            off += 1; break
        if (l & 0xC0) == 0xC0:
            ptr = struct.unpack('!H', buf[off:off+2])[0] & 0x3FFF
            if not jumped: orig = off + 2
            jumped = True; off = ptr; continue
        labels.append(buf[off+1:off+1+l].decode('latin1')); off += 1 + l
    if jumped: off = orig
    return '.'.join(labels), off

def dnsq(name, qtype=1, timeout=2.0):
    ns = RES[0]; qid = random.randint(0, 65535)
    pkt = struct.pack('!HHHHHH', qid, 0x0100, 1, 0, 0, 0) + enc_name(name) + struct.pack('!HH', qtype, 1)
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.settimeout(timeout)
    try:
        s.sendto(pkt, (ns, 53)); data, _ = s.recvfrom(4096)
    except Exception:
        s.close(); return -1, []
    s.close()
    try:
        rid, flags, qd, an, ns_, ar = struct.unpack('!HHHHHH', data[:12])
        rcode = flags & 0xF; off = 12
        for _ in range(qd):
            _, off = parse_name(data, off); off += 4
        ans = []
        for _ in range(an):
            nm, off = parse_name(data, off)
            typ, cls, ttl, rdlen = struct.unpack('!HHIH', data[off:off+10]); off += 10
            if typ == 1 and rdlen == 4: ans.append(socket.inet_ntoa(data[off:off+4]))
            elif typ == 5:
                cn, _ = parse_name(data, off); ans.append('CN:' + cn.lower())
            off += rdlen
        return rcode, ans
    except Exception:
        return -2, []

NAMES = ['monitoring', 'rg-onboarding', 'www.rg-onboarding', 'rg-xexec-redirects',
         'www.rg-xexec-redirects', 'xexec-redirects', 'www.rg-pma',
         'tableau-prod-2024-2-5', 'rg-core', 'www.rg-core', 'api.rg-core', 'trunk.rg-core',
         'zzq1.rg-core', 'zzq2.trunk.rg-core', 'zzq3.perkz.rg-core',
         'onboarding.production', 'rg-onboarding.production']
Z = 'production.core.rg-cdn.net'

for n in NAMES:
    fq = n + '.' + Z
    rc, ans = dnsq(fq)
    print('D', fq, rc, ' '.join(ans))

resolved = {}
for n in NAMES:
    fq = n + '.' + Z
    rc, ans = dnsq(fq)
    ips = [a for a in ans if ':' not in a]
    if ips:
        resolved[fq] = ips[0]

def probe(ip, port, tlsflag, host, t=3.0, mx=900):
    try:
        s = socket.create_connection((ip, port), timeout=t); s.settimeout(t)
        if tlsflag:
            cs = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); cs.check_hostname = False; cs.verify_mode = ssl.CERT_NONE
            s = cs.wrap_socket(s, server_hostname=host)
        s.sendall(('GET / HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\nConnection: close\r\n\r\n' % host).encode())
        d = b''
        while len(d) < mx:
            try: x = s.recv(1024)
            except Exception: break
            if not x: break
            d += x
        s.close()
        head, _, body = d.partition(b'\r\n\r\n')
        hl = head.decode('latin1', 'replace').split('\r\n')
        st = (hl[0] if hl else '')[:40]
        srv = ''
        for h in hl[1:]:
            if h.lower().startswith('server:'): srv = h[:60]
        bt = body[:90].decode('latin1', 'replace').replace('\r', ' ').replace('\n', ' ')
        return '%s | %s | %s' % (st, srv, bt)
    except Exception as e:
        return 'ERR %s %s' % (type(e).__name__, str(e)[:40])

for fq, ip in resolved.items():
    short = fq.split('.')[0] + ('.' + fq.split('.')[1] if fq.split('.')[0] == 'zzq1' or 'rg-core' in fq else '')
    print('S', fq.split('.')[0], ip, probe(ip, 443, True, fq)[:190])
    print('P', fq.split('.')[0], ip, probe(ip, 80, False, fq)[:190])
print('DONE')
