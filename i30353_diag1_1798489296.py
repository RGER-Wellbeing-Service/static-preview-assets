import subprocess
def sh(c):
    return subprocess.run(c, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.decode('utf8','replace')
print('--- ps ---')
print(sh("ps -eo pid,etime,args | grep -E 'chromium|Xvfb' | grep -v grep | head -12")[:1200])
print('--- log ---')
try:
    print(open('/tmp/t30279/a_chrome.log','rb').read()[-1500:].decode('utf8','replace'))
except Exception as e:
    print('nolog', e)
print('--- ls ---')
print(sh("ls -la /tmp/t30279 | tail -25")[:800])
print('--- ports ---')
print(sh("ss -ltn 2>/dev/null | head -25")[:900])
print('--- df ---')
print(sh("df -h /tmp | tail -2")[:200])
