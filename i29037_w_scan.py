import sys, os, time, re, html, json, threading, http.client

MODE = sys.argv[1] if len(sys.argv) > 1 else 'launch'
SELF = '/tmp/w38710_scan.py'
STATE = '/tmp/w38710_scan_state.json'
RESULT = '/tmp/w38710_scan_result.txt'
HITF = '/tmp/w38710_hits.jsonl'
LOG = '/tmp/w38710_scan.log'

if MODE == 'launch':
    import subprocess
    log = open(LOG, 'ab')
    p = subprocess.Popen(['python3', SELF, 'bg'], stdout=log, stderr=subprocess.STDOUT,
                         stdin=subprocess.DEVNULL, start_new_session=True)
    print('LAUNCHED pid=%d' % p.pid)
    sys.exit(0)

if MODE == 'status':
    print('FILES:', [f + ':' + str(os.path.getsize('/tmp/' + f)) for f in os.listdir('/tmp') if 'i38710' in f])
    try:
        st = json.load(open(STATE))
        print('PROGRESS done=%d total=%d rows=%d errs=%d' % (st.get('done', 0), len(st.get('pages', [])), st.get('rows', 0), len(st.get('errs', []))))
        print('HITS', json.dumps(st.get('hits', {}), sort_keys=True))
        print('TOPHOSTS', json.dumps(sorted(st.get('hosts', {}).items(), key=lambda x: -x[1])[:10]))
        h = sorted(st.get('hist', {}).items(), key=lambda x: -x[1])
        print('JT top', json.dumps(h[:15]))
    except Exception as e:
        print('no state', repr(e)[:100])
    if os.path.exists(RESULT):
        print('=== RESULT (tail 2400) ===')
        b = open(RESULT, 'rb').read()
        sys.stdout.buffer.write(b[-2400:])
    sys.exit(0)

# ---- bg mode ----
HOST = '172.16.1.19'; PORT = 7420
KW = {
 'rewardgateway': r'rewardgateway',
 'wb.rg': r'wb\.rewardgateway',
 'tango': r'\btango\b',
 'svs': r'\bsvs\b',
 'rootkey': r'rootkey',
 'wsse': r'wsse',
 'platformkey': r'platformkey',
 'client_secret': r'client_secret',
 'merchant': r'\bmerchant',
 'signature': r'signature',
 '694652915633': r'694652915633',
 'akia': r'\bAKIA',
 'httpurl': r'https?://',
 'token': r'token',
 'credential': r'credential',
 'rg': r'\brg\b|\brg[_\-/]',
 'reward': r'\breward',
}
lock = threading.Lock()

def ttxt(x):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', x))).strip()

def hget(conn, path):
    conn.request('GET', path, headers={'Accept': '*/*', 'Connection': 'keep-alive'})
    r = conn.getresponse()
    return r.read().decode('utf-8', 'replace')

def parse_rows(b):
    out = []
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', b, flags=re.S):
        tds = re.findall(r'<td[^>]*>(.*?)</td>', tr, flags=re.S)
        cells = [c for c in (ttxt(x) for x in tds) if c]
        ai = None
        for i, c in enumerate(cells):
            if c.startswith('{'):
                ai = i; break
        if ai is None or ai < 1: continue
        q = cells[ai-2] if ai >= 2 else ''
        out.append((q, cells[ai-1], cells[ai]))
    return out

def load_state():
    if os.path.exists(STATE):
        try: return json.load(open(STATE))
        except Exception: pass
    return None

def save_state(st):
    tmp = STATE + '.tmp'
    json.dump(st, open(tmp, 'w'))
    os.replace(tmp, STATE)

def discover():
    c = http.client.HTTPConnection(HOST, PORT, timeout=20)
    stats = hget(c, '/stats')
    open('/tmp/w38710_stats.json', 'w').write(stats)
    pages = []
    meta = {}
    for base, key in [('/morgue', 'M'), ('/scheduled', 'S'), ('/retries', 'R')]:
        b = hget(c, base + '?page=1')
        open('/tmp/w38710_first_%s.html' % key, 'w').write(b)
        nums = [int(x) for x in re.findall(r'\?page=(\d+)', b)]
        mx = max(nums) if nums else 1
        meta[key] = {'max': mx, 'rows1': len(parse_rows(b)), 'len1': len(b)}
        pages += [(base + '?page=%d' % i, key) for i in range(1, mx + 1)]
    c.close()
    return pages, meta, stats

def main():
    st = load_state()
    if st is None or st.get('done', 0) >= len(st.get('pages', [])):
        pages, meta, stats = discover()
        st = {'pages': pages, 'meta': meta, 'done': 0, 'rows': 0, 'hist': {}, 'hits': {}, 'hosts': {},
              'samples': {}, 'errs': [], 'failed': [], 't0': time.time(), 'stats': stats}
        save_state(st)
    pages = st['pages']
    total = len(pages)
    idx_box = [st.get('done', 0)]

    def worker():
        conn = http.client.HTTPConnection(HOST, PORT, timeout=15)
        while True:
            with lock:
                i = idx_box[0]
                if i >= total:
                    return
                idx_box[0] = i + 1
            path, key = pages[i]
            b = None
            for attempt in range(3):
                try:
                    b = hget(conn, path); break
                except Exception as e:
                    try: conn.close()
                    except Exception: pass
                    conn = http.client.HTTPConnection(HOST, PORT, timeout=15)
            with lock:
                if b is None:
                    if path not in st['failed']: st['failed'].append(path)
                    continue
                rows = parse_rows(b)
                st['rows'] += len(rows)
                for q, jt, args in rows:
                    st['hist'][jt] = st['hist'].get(jt, 0) + 1
                    text = jt + ' ' + args
                    for k, pat in KW.items():
                        if re.search(pat, text, flags=re.I):
                            st['hits'][k] = st['hits'].get(k, 0) + 1
                            key2 = k
                            if k not in ('token', 'rg', 'reward'):
                                lst = st['samples'].setdefault(k, [])
                                if len(lst) < 5 and len(lst) < 5:
                                    ent = [path, jt, args[:400]]
                                    if ent not in lst:
                                        lst.append(ent)
                                        try:
                                            with open(HITF, 'a') as f: f.write(json.dumps({'kw': k, 'page': path, 'jt': jt, 'args': args[:1500]}) + '\n')
                                        except Exception: pass
                    for h in re.findall(r'https?://([A-Za-z0-9\.\-]+)', args):
                        st['hosts'][h] = st['hosts'].get(h, 0) + 1
                st['done'] = idx_box[0]
                if st['done'] % 200 == 0:
                    save_state(st)

    ths = [threading.Thread(target=worker) for _ in range(12)]
    for t in ths: t.start()
    for t in ths: t.join()
    st['done'] = total
    st['finished'] = time.time()
    save_state(st)

    # retry failed pages once
    left = list(st.get('failed', []))
    if left:
        c = http.client.HTTPConnection(HOST, PORT, timeout=20)
        for path in left:
            try:
                b = hget(c, path)
                rows = parse_rows(b)
                st['rows'] += len(rows)
                for q, jt, args in rows:
                    st['hist'][jt] = st['hist'].get(jt, 0) + 1
                    text = jt + ' ' + args
                    for k, pat in KW.items():
                        if re.search(pat, text, flags=re.I):
                            st['hits'][k] = st['hits'].get(k, 0) + 1
                st['failed'].remove(path)
            except Exception: pass
        save_state(st)

    # write result
    out = []
    out.append('STATS ' + st.get('stats', '')[:1100])
    out.append('META ' + json.dumps(st.get('meta', {})))
    out.append('DONE pages=%d rows=%d failed=%d secs=%.0f' % (total, st['rows'], len(st.get('failed', [])), time.time() - st.get('t0', time.time())))
    out.append('HITS ' + json.dumps(st['hits'], sort_keys=True))
    out.append('HOSTS ' + json.dumps(sorted(st['hosts'].items(), key=lambda x: -x[1])[:25]))
    srt = sorted(st['hist'].items(), key=lambda x: -x[1])
    out.append('JTYPES n=%d uniq=%d :: %s' % (sum(st['hist'].values()), len(st['hist']), json.dumps(srt[:60])))
    for k in st['samples']:
        for path, jt, a in st['samples'][k][:3]:
            out.append('SAMP[%s] %s %s %s' % (k, path, jt, a[:350]))
    try:
        rb = open('/tmp/w38710_first_R.html').read()
        out.append('RETRIES_TXT ' + ttxt(rb)[:600])
    except Exception: pass
    open(RESULT, 'w').write('\n'.join(out))
    try: os.remove(HITF + '.done')
    except Exception: pass
    open('/tmp/w38710_scan.done', 'w').write('ok')

main()
