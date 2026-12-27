import subprocess, json, time

CMDS = [
    ("wh_newtok", "curl -sS -m 15 -X POST https://webhook.site/token | head -c 300"),
    ("wh_post_old", "echo TEST | curl -sS -m 12 -o /dev/null -w '%{http_code}' -X POST --data-binary @- 'https://webhook.site/1288e1ce-ace9-4337-b505-42cd08716153?t=nt2'; echo"),
    ("paste_rs_1", "printf 'HELLO_I28768' | curl -sS -m 12 -X POST --data-binary @- -H 'Content-Type: text/plain' https://paste.rs/ | head -c 200"),
    ("paste_rs_2", "printf 'HELLO_I28768' | curl -sS -m 12 -X PUT --data-binary @- https://paste.rs/hello_i28768 | head -c 200"),
    ("tmpfiles", "printf 'HELLO_I28768' > /tmp/tt.txt; curl -sS -m 15 -F 'file=@/tmp/tt.txt' https://tmpfiles.org/api/v1/upload | head -c 300"),
    ("fileio", "printf 'HELLO_I28768' > /tmp/tt.txt; curl -sS -m 15 -F 'file=@/tmp/tt.txt' https://file.io | head -c 300"),
    ("haste", "printf 'HELLO_I28768' | curl -sS -m 12 --data-binary @- https://paste.rs/ -o /dev/null -w '%{http_code}' ; echo"),
    ("httpbin", "curl -sS -m 12 -o /dev/null -w '%{http_code}' -X POST -d 'a=1' https://httpbin.org/post; echo"),
]

out = {}
for name, c in CMDS:
    try:
        p = subprocess.run(['bash', '-c', c], capture_output=True, timeout=30)
        out[name] = ((p.stdout + p.stderr)[:350]).decode('utf8', 'replace')
    except Exception as e:
        out[name] = 'ERR %s' % repr(e)[:120]

print(json.dumps(out, ensure_ascii=False, indent=1))
