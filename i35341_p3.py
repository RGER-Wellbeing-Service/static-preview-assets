import os, subprocess
def sh(c,n=400):
    try: return subprocess.check_output(c, shell=True, stderr=subprocess.STDOUT, timeout=5).decode('utf8','replace').replace('\n','|').strip()[:n]
    except Exception as e: return 'ERR:%s'%str(e)[:60]
print('ENV', ';'.join('%s=%s'%(k,v) for k,v in sorted(os.environ.items()) if 'proxy' in k.lower() or 'PROXY' in k)[:500])
print('ENVALL', ';'.join('%s=%s'%(k,v[:30]) for k,v in sorted(os.environ.items()))[:600])
print('P1', open('/proc/1/cmdline').read().replace('\0',' ')[:200])
print('P1ENV', open('/proc/1/environ').read().replace('\0',';')[:500])
print('CAP', sh('grep Cap /proc/self/status'), '|', sh('capsh --print 2>/dev/null | head -2'))
print('RUN', sh('ls -la /var/run/ /run/ 2>/dev/null | head -30',600))
print('LS', sh('ls / ',300))
print('NET', sh('ip -br link; cat /proc/net/route',400))
print('IPX', sh('cat /etc/environment /etc/profile.d/* 2>/dev/null',300))
print('END')
