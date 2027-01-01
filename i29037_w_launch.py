import os, subprocess
print('HEAD:', open('/tmp/w_scan.py').read()[:500].replace('\n',' | '))
r = subprocess.run("cp /tmp/w_scan.py /tmp/w38710_scan.py && python3 /tmp/w38710_scan.py launch", shell=True, capture_output=True, text=True)
print('LAUNCH_OUT:', r.stdout.strip(), r.stderr.strip()[:300])
print('LS:', [(f, os.path.getsize('/tmp/'+f)) for f in sorted(os.listdir('/tmp')) if 'w38710' in f])
