import socket, ssl, time, json, sys, urllib.request, http.client

def egress():
    out = []
    for url in ['https://checkip.amazonaws.com', 'https://api.ipify.org']:
        try:
            r = urllib.request.urlopen(url, timeout=6)
            out.append(url.split('//')[1].split('/')[0] + '=' + r.read().decode().strip())
        except Exception as e:
            out.append(url.split('//')[1].split('/')[0] + '=ERR:' + repr(e)[:50])
    return ' '.join(out)

print('HOST', socket.gethostname())
print('EGRESS', egress())

hosts = ['webservices.storedvalue.com', 'webservices-cert.storedvalue.com',
         'svc.storedvalue.com', 'svc-cert.storedvalue.com',
         'portal.storedvalue.com', 'wbicert.storedvalue.com',
         'sftp.storedvalue.com', 'ftp.storedvalue.com',
         'wbiprod.storedvalue.com']

for h in hosts:
    try:
        ips = sorted(set(x[4][0] for x in socket.getaddrinfo(h, 443, proto=socket.IPPROTO_TCP)))
    except Exception as e:
        ips = ['DNSERR:' + repr(e)[:60]]
    print('DNS', h, ','.join(ips))

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

def https_probe(host, path, timeout=10, method='GET', hdrs=None, body=None, tag=''):
    t0 = time.time()
    try:
        c = http.client.HTTPSConnection(host, 443, timeout=timeout, context=ctx)
        h = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36',
             'Accept': '*/*', 'Connection': 'close'}
        if hdrs: h.update(hdrs)
        c.request(method, path, body=body, headers=h)
        r = c.getresponse()
        b = r.read(2000)
        cert = ''
        try:
            sc = c.sock.getpeercert(binary_form=False)
            cert = ''
        except Exception:
            pass
        print('HTTP %s%s -> %s len=%d time=%.1fs body=%r' % (host, path, r.status, len(b), time.time()-t0, b[:160]))
        try:
            c.close()
        except Exception:
            pass
    except Exception as e:
        print('ERR %s%s -> %s: %s time=%.1fs' % (host, path, type(e).__name__, str(e)[:90], time.time()-t0))

https_probe('portal.storedvalue.com', '/')
https_probe('wbicert.storedvalue.com', '/')
https_probe('sftp.storedvalue.com', '/')
https_probe('sftp.storedvalue.com', '/webclient/Dashboard.xhtml')
https_probe('webservices-cert.storedvalue.com', '/svsxml/services/SVSXMLWay?wsdl')
https_probe('svc-cert.storedvalue.com', '/oltp-gift/')
https_probe('webservices.storedvalue.com', '/svsxml/services/SVSXMLWay?wsdl')
https_probe('svc.storedvalue.com', '/oltp-gift/')
