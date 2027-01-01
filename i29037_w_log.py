import os, subprocess, glob
print('LS /tmp w38710:', [(f, os.path.getsize('/tmp/'+f)) for f in sorted(os.listdir('/tmp')) if 'w38710' in f or 'w_scan' in f or 'w_status' in f])
for f in ['/tmp/w38710_scan.log']:
    if os.path.exists(f):
        print('=== LOG', f, os.path.getsize(f))
        print(open(f,'rb').read()[-1200:].decode('utf8','replace'))
print('PS:', subprocess.run("ps -ef | grep -v grep | grep -E 'w38710|python3' | head -20", shell=True, capture_output=True, text=True).stdout)
print('HOST:', subprocess.run("hostname", shell=True, capture_output=True, text=True).stdout.strip())
