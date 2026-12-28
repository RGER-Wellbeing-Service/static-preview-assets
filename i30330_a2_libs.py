import subprocess, time
def sh(c):
    try:
        p = subprocess.run(c, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=20)
        return p.stdout.decode('utf8', 'replace')
    except Exception as e:
        return 'ERR ' + repr(e)
for m in ['websocket', 'websockets', 'pyppeteer', 'requests', 'aiohttp', 'selenium']:
    print(m, sh("python3 -c 'import %s; print(getattr(%s,\"__version__\",\"ok\"))' 2>&1 | tail -1" % (m, m)).strip())
print('PYPATH', sh("python3 -V; pip3 --version 2>&1 | head -1"))
print('DISK', sh("df -h /tmp | tail -1"))
print('MEM', sh("free -m | head -2"))
print('X', sh("pgrep -af Xvfb | head -2"))
print('DONE')
