import os, subprocess, time, glob

def sh(c, t=15):
    try:
        return subprocess.run(c, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=t).stdout.decode('utf8','replace')
    except Exception as e:
        return 'ERR ' + repr(e)

print('DIAG START', time.strftime('%H:%M:%S'))
print('PS', sh("ps -eo pid,ppid,etime,comm,args | grep -E 'python|chrom|Xvfb' | grep -v grep | cut -c1-160")[:1500])
print('SS', sh("ss -ltnp 2>/dev/null | cut -c1-120")[:1200])
print('LS', sh("ls -la /tmp/t31160 2>/dev/null | head -20")[:800])
print('LOAD', sh("cat /proc/loadavg; free -m | head -2")[:300])
print('DONE')
