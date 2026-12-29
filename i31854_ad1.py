#!/usr/bin/env python3
import socket, struct, time, sys

def qname(name):
    return b''.join(bytes([len(x)]) + x.encode() for x in name.strip('.').split('.')) + b'\x00'

def skip(d, off):
    while True:
        l = d[off]
        if l == 0: return off + 1
        if l & 0xC0 == 0xC0: return off + 2
        off += l + 1

def dnsq(server, name, qtype=1, timeout=4):
    pkt = struct.pack('>HHHHHH', 0x3185, 0x0100, 1, 0, 0, 0) + qname(name) + struct.pack('>HH', qtype, 1)
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.settimeout(timeout)
    try:
        s.sendto(pkt, (server, 53))
        d, _ = s.recvfrom(4096)
        flags = struct.unpack('>H', d[2:4])[0]; rcode = flags & 0xF
        qd, an = struct.unpack('>HH', d[4:8])
        off = 12
        for _ in range(qd): off = skip(d, off) + 4
        out = []
        for _ in range(an):
            off = skip(d, off)
            t, cl, ttl, rl = struct.unpack('>HHIH', d[off:off+10]); off += 10
            rdata = d[off:off+rl]; off += rl
            if t == 1 and rl == 4: out.append('A=%d.%d.%d.%d' % tuple(rdata))
            elif t == 5: out.append('CNAME')
            elif t == 33 and rl >= 7:
                pri, w, pt = struct.unpack('>HHH', rdata[:6])
                # target domain name
                tn = []
                o = 6
                while o < rl and rdata[o] != 0:
                    ln = rdata[o]; tn.append(rdata[o+1:o+1+ln].decode('latin1')); o += 1 + ln
                out.append('SRV=%d %d %d %s' % (pri, w, pt, '.'.join(tn)))
            elif t == 16: out.append('TXT')
            elif t == 2: out.append('NS')
            elif t == 6: out.append('SOA')
            else: out.append('T%d' % t)
        return 'rc=%d an=%d %s' % (rcode, an, ','.join(out)[:180])
    except Exception as e:
        return 'ERR %r' % (e,)
    finally:
        s.close()

NAMES = ['p1vwrodc1.ad.storedvalue.us', 'registry.ad.storedvalue.us', 'ad.storedvalue.us',
         'p1vwrodc1', 'registry', 'p1vwrodc1.ad.storedvalue.us.']
print('RESOLV', open('/etc/resolv.conf').read().replace('\n', ' | ')[:200], flush=True)
for n in NAMES:
    try:
        print('GAI|%s|%s' % (n, sorted(set(a[4][0] for a in socket.getaddrinfo(n, 389, socket.AF_INET)))), flush=True)
    except Exception as e:
        print('GAI|%s|ERR %s' % (n, str(e)[:70]), flush=True)

SRV = ['_ldap._tcp.ad.storedvalue.us', '_kerberos._tcp.ad.storedvalue.us', '_kpasswd._tcp.ad.storedvalue.us',
       '_gc._tcp.ad.storedvalue.us', '_ldap._tcp.dc._msdcs.ad.storedvalue.us', '_kerberos._tcp.dc._msdcs.ad.storedvalue.us']
for sv in ('127.0.0.11', '10.32.0.2'):
    for n in ['p1vwrodc1.ad.storedvalue.us', 'registry.ad.storedvalue.us', 'ad.storedvalue.us']:
        print('DNS|%s|%s|A|%s' % (sv, n, dnsq(sv, n, 1)), flush=True)
    for n in SRV:
        print('DNS|%s|%s|SRV|%s' % (sv, n, dnsq(sv, n, 33)), flush=True)

# connectivity baseline: VPC resolver TCP 53 and Wellbeing internal redis 10.32.161.226
for ip, p in [('10.32.0.2', 53), ('10.32.0.2', 389), ('10.32.0.2', 88), ('10.32.161.226', 6379)]:
    s = socket.socket(); s.settimeout(4)
    r = s.connect_ex((ip, p)); s.close()
    print('BASE|%s|%d|r=%d' % (ip, p, r), flush=True)

# if any IP resolved, TCP port sweep
IPS = set()
for n in NAMES:
    try:
        for a in socket.getaddrinfo(n, 389, socket.AF_INET):
            IPS.add(a[4][0])
    except Exception:
        pass
print('RESOLVED_IPS', sorted(IPS), flush=True)
PORTS = [53, 88, 135, 139, 389, 445, 636, 3268, 5985, 3389, 80, 443]
for ip in sorted(IPS):
    for p in PORTS:
        s = socket.socket(); s.settimeout(4); t0 = time.time()
        r = s.connect_ex((ip, p)); s.close()
        print('TCP|%s|%d|r=%d|%.2fs' % (ip, p, r, time.time()-t0), flush=True)
print('DONE', flush=True)
