import os, subprocess
def sh(c,n=300):
    try: return subprocess.check_output(c, shell=True, stderr=subprocess.STDOUT, timeout=5).decode('utf8','replace').replace('\n','|').strip()[:n]
    except Exception as e: return 'ERR:%s'%str(e)[:60]
print('ENV', ';'.join('%s=%s'%(k,v) for k,v in sorted(os.environ.items()))[:1900])
print('LSAPP', sh('ls -la /app | head -30',400))
print('LSRUN', sh('ls -la /var/run/docker.sock /run/docker.sock 2>&1; mount | head -20',400))
print('END')
