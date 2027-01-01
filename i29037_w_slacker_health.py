import urllib.request, socket
for name, ip in [('slacker','172.16.1.120'),('syncer','172.16.1.167'),('sender','172.16.1.197'),('notifier','172.16.1.205'),('maker','172.16.1.144')]:
    for port in [80]:
        try:
            r=urllib.request.urlopen('http://%s:%d/health'%(ip,port), timeout=5)
            print(name, port, r.status, r.read(200))
        except urllib.error.HTTPError as e:
            print(name, port, 'HTTP', e.code, e.read(200)[:150])
        except Exception as e:
            print(name, port, 'EXC', type(e).__name__, str(e)[:80])
    s=None
    try:
        s=socket.create_connection((ip,80), timeout=3); s.close(); print(name,'TCP80 OPEN')
    except Exception as e: print(name,'TCP80', type(e).__name__)
