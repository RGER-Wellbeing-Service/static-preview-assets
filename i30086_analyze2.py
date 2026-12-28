import json, re, sys

D = '/tmp/i30040/'
OUT = []
def say(*a):
    OUT.append(' '.join(str(x) for x in a))

try:
    import collections
    c = collections.Counter()
    first = {}
    last = {}
    hits = []
    n_lines = 0
    sample = None
    for l in open(D + 'act.jsonl'):
        try: d = json.loads(l)
        except: continue
        n_lines += 1
        if sample is None and d.get('c'):
            sample = d['c'][0]
        for x in d.get('c', []):
            uri = str(x[2]) if len(x) > 2 else ''
            c[uri] += 1
            if uri not in first: first[uri] = d.get('t')
            last[uri] = d.get('t')
            if '65.82' in uri or 'storedvalue' in uri.lower():
                hits.append((d.get('t'), d.get('side'), x))
    say('ACT_LINES', n_lines)
    say('SAMPLE_CONN', sample)
    say('UNIQUE_URIS', len(c))
    for u, k in c.most_common(60):
        say('  URI %s n=%d first=%s last=%s' % (u, k, int(first[u]), int(last[u])))
    say('URI_65.82_or_storedvalue_HITS', len(hits))
    for h in hits[:10]: say('  HIT', h)
except Exception as e:
    say('err', repr(e))

TXT = '\n'.join(OUT)
open('/tmp/i30086_an2.out', 'w').write(TXT)
st = int(sys.argv[1]) if len(sys.argv) > 1 else 0
print('TOTAL_LEN', len(TXT))
print(TXT[st:st + 3200])
