import json, re, sys

D = '/tmp/i30040/'
OUT = []
def say(*a):
    OUT.append(' '.join(str(x) for x in a))

# 1. fq_digest: resets/newnames related to storedvalue / 65.82
try:
    n_rs = 0; samples = []
    for l in open(D + 'fq_digest.jsonl'):
        try: d = json.loads(l)
        except: continue
        rs = [x for x in (d.get('resets') or []) if 'storedvalue' in str(x[0]).lower() or str(x[0]).startswith('65.82')]
        nn = [x for x in (d.get('newnames') or []) if 'storedvalue' in str(x[0]).lower() or str(x[0]).startswith('65.82')]
        if rs or nn:
            n_rs += 1
            if len(samples) < 25:
                samples.append((d.get('t'), d.get('side'), rs[:2], nn[:2]))
    say('FQ_STORED_CHANGE_ENTRIES', n_rs)
    for s in samples: say('  ', s)
except Exception as e:
    say('fq err', repr(e))

# 2. act.jsonl: any remote 65.82.130.x?
try:
    n65 = 0; samples65 = []
    first_seen = {}
    for l in open(D + 'act.jsonl'):
        try: d = json.loads(l)
        except: continue
        for c in d.get('c', []):
            rem = str(c[0])
            if '65.82' in rem:
                n65 += 1
                if len(samples65) < 10: samples65.append((d.get('t'), d.get('side'), c))
            if rem and rem not in first_seen: first_seen[rem] = d.get('t', 0)
    say('ACT_REMOTE_65.82_COUNT', n65, samples65[:5])
    # dests first seen after trigger
    trig = 1798459257
    late = sorted([(t, r) for r, t in first_seen.items() if t and t >= trig])
    say('ACT_DESTS_FIRSTSEEN_AFTER_TRIGGER', len(late))
    for t, r in late[:80]: say('  LATE', int(t), r)
except Exception as e:
    say('act err', repr(e))

# 3. kw.txt unique storedvalue hostnames + any line with UsernameToken/Auth-Message
try:
    hosts = set(); odd = []
    for l in open(D + 'kw.txt', errors='replace'):
        low = l.lower()
        if 'storedvalue' in low or '65.82.130' in low:
            for m in re.finditer(r'[a-z0-9\.\-]*storedvalue\.com', low):
                hosts.add(m.group(0))
        for kw in ('usernametoken', 'auth-message', 'merchantnumber', 'rootkey', 'dxrwg', 'dxcrg', 'orderno', 'orderreference', 'external_reference'):
            if kw in low and len(odd) < 40:
                odd.append((kw, l[:200].strip()))
    say('KW_UNIQUE_STORED_HOSTS', len(hosts), sorted(hosts)[:60])
    say('KW_ODD_LINES', len(odd))
    for kw, l in odd[:40]: say('  ODD', kw, l[:180])
except Exception as e:
    say('kw err', repr(e))

# 4. poll.log FQ_CHANGE lines putting storedvalue in new names
try:
    n = 0; sm = []
    for l in open(D + 'poll.log', errors='replace'):
        if 'FQ_CHANGE' in l and 'storedvalue' in l.lower():
            n += 1
            if len(sm) < 10: sm.append(l[:300].strip())
    say('POLLLOG_FQCHANGE_STOREDVAL', n)
    for s in sm: say('  ', s)
except Exception as e:
    say('log err', repr(e))

TXT = '\n'.join(OUT)
open('/tmp/i30086_an.out','w').write(TXT)
st = int(sys.argv[1]) if len(sys.argv)>1 else 0
print('TOTAL_LEN', len(TXT))
print(TXT[st:st+3200])
