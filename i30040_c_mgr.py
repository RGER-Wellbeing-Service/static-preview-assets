import socket, re
IPS=['52.49.32.208','63.32.253.39','52.211.245.58','10.31.169.148','10.31.221.97','10.31.242.36']
def mgr(ipp, what, timeout=5, maxread=200000):
    try:
        s=socket.create_connection((ipp,80), timeout=3); s.settimeout(timeout)
        s.sendall(('GET cache_object://localhost/%s HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n'%what).encode())
        d=b''
        while True:
            x=s.recv(65536)
            if not x: break
            d+=x
            if len(d)>maxread: break
        s.close()
        if b'\r\n\r\n' in d:
            hdr, body = d.split(b'\r\n\r\n',1)
        else:
            hdr, body = b'', d
        status = hdr.split(b'\n')[0].decode('utf8','replace').strip() if hdr else ''
        return status, body
    except Exception as e:
        return 'ERR '+repr(e)[:80], b''
for ip in IPS:
    st,b=mgr(ip,'info')
    t=b.decode('utf8','replace')
    svc=re.search(r'Service Name:\s*(.*)', t)
    start=re.search(r'Start Time:\s*(.*)', t)
    print('INFO %s [%s] svc=%s start=%s'%(ip, st[:40], svc.group(1).strip() if svc else '?', start.group(1).strip() if start else '?'))
# compare active on first rg and first tp
a1=mgr(IPS[0],'active_requests',timeout=4)[1].decode('utf8','replace')
a2=mgr(IPS[3],'active_requests',timeout=4)[1].decode('utf8','replace')
r1=sorted(re.findall(r'remote: (\S+)', a1)); r2=sorted(re.findall(r'remote: (\S+)', a2))
print('ACTIVE_SAME', r1==r2, len(r1), len(r2), r1[:4], r2[:4])
for what in ['', 'menu', 'server_list', 'peer_select', 'config', 'squid.conf', 'stats']:
    st,b=mgr(IPS[0], what, timeout=4, maxread=60000)
    t=b.decode('utf8','replace')
    print('PAGE %r [%s] len=%d :: %s'%(what, st[:30], len(b), re.sub(r'\s+',' ',t[:200])))
