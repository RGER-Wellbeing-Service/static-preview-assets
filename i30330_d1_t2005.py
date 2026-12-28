import subprocess, time, os, json, urllib.request

def sh(c, t=25):
    try:
        return subprocess.run(c, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=t).stdout.decode('utf8', 'replace')
    except Exception as e:
        return 'ERR ' + repr(e)

print('DATE', time.strftime('%H:%M:%S'))
print('LOG_c9', sh("tail -c 1000 /tmp/t30279/c9_chrome.log | tr '\\n' ' '")[:1000])
print('LOG_c8', sh("tail -c 500 /tmp/t30279/c8_chrome.log | tr '\\n' ' '")[:500])
print('DMESG', sh("dmesg 2>/dev/null | tail -8 | tr '\\n' ' '")[:800])
print('CGMEM', sh("ls /sys/fs/cgroup/memory* 2>/dev/null | head -5; cat /sys/fs/cgroup/memory/memory.failcnt 2>/dev/null; cat /sys/fs/cgroup/memory/memory.max_usage_in_bytes 2>/dev/null; cat /sys/fs/cgroup/memory/memory.limit_in_bytes 2>/dev/null; cat /sys/fs/cgroup/memory.events 2>/dev/null | head -5")[:500])
print('FREE', sh("free -m | head -2 | tr '\\n' ' '")[:200])

# stability test: launch chromium without navigation, poll /json/version for 60s
os.system("pkill -9 -f prof_d1 || true")
subprocess.Popen(['/usr/lib/chromium/chromium', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu',
                  '--disable-blink-features=AutomationControlled', '--window-size=1366,900',
                  '--user-data-dir=/tmp/t30279/prof_d1', '--remote-debugging-port=9341', 'about:blank'],
                 stdout=open('/tmp/t30279/d1_chrome.log', 'wb'), stderr=subprocess.STDOUT, preexec_fn=os.setsid)
t0 = time.time()
dead_at = None
while time.time() - t0 < 60:
    try:
        with urllib.request.urlopen('http://127.0.0.1:9341/json/version', timeout=3) as f:
            json.loads(f.read().decode())
        ok = 'up'
    except Exception as e:
        ok = 'DOWN ' + repr(e)[:60]
        dead_at = round(time.time() - t0, 1)
        break
    time.sleep(5)
print('STAB', ok, 'dead_at', dead_at, 'elapsed', round(time.time() - t0, 1))
print('LOG_d1', sh("tail -c 800 /tmp/t30279/d1_chrome.log | tr '\\n' ' '")[:800])
os.system("pkill -9 -f prof_d1 || true")
print('DONE')
