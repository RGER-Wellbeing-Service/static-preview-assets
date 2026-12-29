#!/usr/bin/env python3
# i31904 phase1b: compact DNS + TCP summary from thumbor.wb container
import socket, struct, time, subprocess

T0 = time.time()
def out(*a):
    print(*a, flush=True)

try:
    out('RESOLV', open('/etc/resolv.conf').read().replace('\n', ' ')[:140])
except Exception as e:
    out('RESOLV_ERR', repr(e)[:60])
try:
    r = subprocess.run(['hostname', '-I'], capture_output=True, timeout=5)
    out('HOSTIP', r.stdout.decode(errors='replace').strip()[:60])
except Exception:
    pass
try:
    r = subprocess.run(['curl', '-sS', '-m', '8', 'https://api.ipify.org'], capture_output=True, timeout=12)
    out('EGRESS_IP', r.stdout.decode(errors='replace').strip()[:50], 'rc=%d' % r.returncode)
except Exception as e:
    out('EGRESS_ERR', repr(e)[:60])

def _qname(name):
    return b''.join(bytes([len(x)]) + x.encode() for x in name.strip('.').split('.')) + b'\x00'

def _skip(d, off):
    while True:
        l = d[off]
        if l == 0:
            return off + 1
        if l & 0xC0 == 0xC0:
            return off + 2
        off += l + 1

def dnsq(server, name, qtype=1, timeout=3):
    pkt = struct.pack('>HHHHHH', 0x3194, 0x0100, 1, 0, 0, 0) + _qname(name) + struct.pack('>HH', qtype, 1)
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(timeout)
    try:
        s.sendto(pkt, (server, 53))
        d, _ = s.recvfrom(4096)
        flags = struct.unpack('>H', d[2:4])[0]
        rcode = flags & 0xF
        qd, an, ns = struct.unpack('>HHH', d[4:10])
        off = 12
        for _ in range(qd):
            off = _skip(d, off) + 4
        outv = []
        for _ in range(an):
            off = _skip(d, off)
            t, cl, ttl, rl = struct.unpack('>HHIH', d[off:off+10])
            off += 10
            rdata = d[off:off+rl]
            off += rl
            if t == 1 and rl == 4:
                outv.append('A=%d.%d.%d.%d' % tuple(rdata))
            elif t == 5:
                o = 0
                lb = []
                while o < rl and rdata[o] != 0:
                    ln = rdata[o]
                    lb.append(rdata[o+1:o+1+ln].decode('latin1'))
                    o += 1 + ln
                outv.append('CNAME=%s' % '.'.join(lb))
            elif t == 33 and rl >= 7:
                pri, w, pt = struct.unpack('>HHH', rdata[:6])
                o = 6
                labels = []
                while o < rl and rdata[o] != 0:
                    ln = rdata[o]
                    labels.append(rdata[o+1:o+1+ln].decode('latin1'))
                    o += 1 + ln
                outv.append('SRV=%d/%d/%d/%s' % (pri, w, pt, '.'.join(labels)))
            elif t == 12:
                o = 0
                labels = []
                while o < rl and rdata[o] != 0:
                    ln = rdata[o]
                    labels.append(rdata[o+1:o+1+ln].decode('latin1'))
                    o += 1 + ln
                outv.append('PTR=%s' % '.'.join(labels))
            else:
                outv.append('T%d' % t)
        return 'rc=%d an=%d %s' % (rcode, an, ','.join(outv)[:120])
    except Exception as e:
        return 'ERR %r' % (e,)
    finally:
        s.close()

NAMES = ['rodc.storedvalue.com', 'batrodc.storedvalue.com', 'adfs.storedvalue.com',
         'adfs-dev.storedvalue.com', 'adfs2.storedvalue.com', 'sts.storedvalue.com',
         'fs.storedvalue.com', 'ad.storedvalue.com', 'dc.storedvalue.com',
         'adfs.corp.storedvalue.com', 'adfs.ad.storedvalue.com',
         'autodiscover.storedvalue.com', 'ravpn1.storedvalue.com']
for sv in ('127.0.0.11', '10.32.0.2'):
    for n in NAMES:
        out('DNS|%s|%s|%s' % (sv, n, dnsq(sv, n, 1)))
SRVS = ['_ldap._tcp.storedvalue.com', '_kerberos._tcp.storedvalue.com',
        '_kpasswd._tcp.storedvalue.com', '_gc._tcp.storedvalue.com',
        '_ldap._tcp.dc._msdcs.storedvalue.com', '_kerberos._tcp.dc._msdcs.storedvalue.com',
        '_ldap._tcp.ad.storedvalue.com', '_ldap._tcp.ad.storedvalue.us']
for n in SRVS:
    out('SRV|10.32.0.2|%s|%s' % (n, dnsq('10.32.0.2', n, 33)))
out('PTR|65.82.130.249|%s' % dnsq('10.32.0.2', '249.130.82.65.in-addr.arpa', 12))
out('PTR|65.82.130.10|%s' % dnsq('10.32.0.2', '10.130.82.65.in-addr.arpa', 12))

# getaddrinfo
for n in NAMES:
    try:
        ips = sorted(set(a[4][0] for a in socket.getaddrinfo(n, 389, socket.AF_INET)))
        out('GAI|%s|%s' % (n, ','.join(ips)[:70]))
    except Exception as e:
        out('GAI|%s|ERR %s' % (n, str(e)[:30]))

def tcp(ip, port, timeout=2):
    s = socket.socket()
    s.settimeout(timeout)
    t = time.time()
    r = s.connect_ex((ip, port))
    dt = int((time.time() - t) * 1000)
    s.close()
    return r, dt

IPS = ['65.82.130.249', '65.82.130.10']
for ip in IPS:
    good = []
    bad = []
    for p in [80, 443, 389, 636, 88, 3268, 3269, 53, 445, 5985, 9389, 3389, 22, 25, 587, 444, 10443, 8443]:
        r, dt = tcp(ip, p)
        (good if r == 0 else bad).append('%d%s' % (p, '' if r == 0 else '(%d)' % r))
    out('TCP|%s|OPEN=%s|CLOSED=%s' % (ip, ','.join(good), ','.join(bad)[:300]))
out('DONE', int(time.time() - T0))
