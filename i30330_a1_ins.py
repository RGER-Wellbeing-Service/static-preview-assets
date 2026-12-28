import subprocess, os, sys, json, glob, time

def sh(c):
    try:
        p = subprocess.run(c, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=20)
        return p.stdout.decode('utf8', 'replace')
    except Exception as e:
        return 'ERR ' + repr(e)

print('DATE', time.strftime('%H:%M:%S'))
print('PKG', sh("python3 -c \"import importlib; print([ (m, bool(importlib.util.find_spec(m))) for m in ['websocket','websockets','pyppeteer','requests','aiohttp'] ])\"").strip())
print('PROC', sh("pgrep -af chromium | head -5").strip()[:800])
print('TMP', sh("ls -la /tmp/t30279 | head -40").strip()[:1500])
print('JSONV', sh("curl -sS -m 5 http://127.0.0.1:9337/json/version | head -c 300; echo; curl -sS -m 5 http://127.0.0.1:9338/json/version | head -c 200").strip()[:500])
print('MYIP', sh("curl -sS -m 10 https://api.ipify.org; echo").strip())
print('DONE')
