import json, re, sys, collections

D = '/tmp/i30040/'
OUT = []
def say(*a):
    OUT.append(' '.join(str(x) for x in a))

try:
    names = collections.Counter()
    n = 0
    for l in open(D + 'fq_digest.jsonl'):
        try: d = json.loads(l)
        except: continue
        for x in (d.get('newnames') or []):
            names[str(x[0])] += 1
        for x in (d.get('resets') or []):
            names[str(x[0])] += 1
        n += 1
    say('FQ_LINES', n, 'UNIQ_NAMES_IN_CHANGE', len(names))
    for nm, k in names.most_common(50):
        say('  NAME %s n=%d' % (nm, k))
    interesting = [nm for nm in names if any(w in nm.lower() for w in ('storedvalue', 'svs', 'xoxoday', 'tango', 'rlink', 'rewardlink', 'rwg', 'dragon', 'gift', 'voucher', 'dxcrg', 'dxrwg'))]
    say('INTERESTING_CHANGE_NAMES', interesting[:40])
except Exception as e:
    say('err1', repr(e))

# tail of fq_digest to get current storedvalue map
try:
    last = None
    for l in open(D + 'fq_digest.jsonl'):
        try: last = json.loads(l)
        except: pass
    say('LAST_FQ_T', last.get('t') if last else None, 'SIDE', last.get('side') if last else None, 'KW_LEN', len(last.get('kw') or []) if last else 0)
    for x in (last.get('kw') or [])[:80]:
        say('  KWL', str(x)[:160])
except Exception as e:
    say('err2', repr(e))

TXT = '\n'.join(OUT)
open('/tmp/i30086_an3.out', 'w').write(TXT)
st = int(sys.argv[1]) if len(sys.argv) > 1 else 0
print('TOTAL_LEN', len(TXT))
print(TXT[st:st + 3200])
