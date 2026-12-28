import subprocess
def sh(c):
    return subprocess.run(c, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.decode('utf8','replace')
print('PS:', sh("ps -eo pid,etime,args | grep -E 'chromium' | grep -v grep | awk '{print $1,$2,substr($0,index($0,$3),120)}' | head -8")[:1000])
print('DTAP:', sh("cat /tmp/t30279/prof_a/DevToolsActivePort 2>&1 | head -3")[:200])
print('SS:', sh("ss -ltn | head -20")[:700])
print('LOGHEAD:', sh("head -c 400 /tmp/t30279/a_chrome.log")[:400])
print('X:', sh("ls /tmp/.X11-unix/ 2>&1")[:100])
