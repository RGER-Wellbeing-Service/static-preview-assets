import socket, time, base64, subprocess

def sh(c, t=25):
    try:
        return subprocess.run(c, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=t).stdout.decode('utf8','replace')
    except Exception as e:
        return 'ERR ' + repr(e)

print('D2 START', time.strftime('%H:%M:%S'))
try:
    ai = socket.getaddrinfo('us.udealproxy.com', 6666)
    print('DNS', ai[0][4] if ai else None, len(ai))
except Exception as e:
    print('DNSERR', repr(e)[:200])

t0 = time.time()
try:
    s = socket.create_connection(('us.udealproxy.com', 6666), timeout=12)
    print('TCP_OK', round(time.time()-t0, 1))
    s.settimeout(12)
    user = 'userId-1906-custom-6459-region-jp-session-Dg2Tst01-sessTime-30-switch-0:ddWehL'
    auth = base64.b64encode(user.encode()).decode()
    req = 'CONNECT tango-portal.tangocard.com:443 HTTP/1.1\r\nHost: tango-portal.tangocard.com:443\r\nProxy-Authorization: Basic %s\r\n\r\n' % auth
    s.sendall(req.encode())
    try:
        d = s.recv(4096)
        print('CONNRESP', repr(d[:200]), round(time.time()-t0, 1))
    except Exception as e:
        print('CONNRECVERR', repr(e), round(time.time()-t0, 1))
    s.close()
except Exception as e:
    print('TCPERR', repr(e), round(time.time()-t0, 1))

r = sh("curl -sS -m 20 -o /dev/null -w '%{http_code}|%{size_download}' -x http://us.udealproxy.com:6666 -U 'userId-1906-custom-6459-region-jp-session-Dg2Tst02-sessTime-30-switch-0:ddWehL' https://tango-portal.tangocard.com/ 2>&1", 30)
print('CURL_DIRECT', r[:200])

r2 = sh("curl -sS -m 15 -o /dev/null -w '%{http_code}|%{size_download}' https://tango-portal.tangocard.com/ 2>&1", 20)
print('CURL_NOPROXY', r2[:200])
print('D2 DONE')
