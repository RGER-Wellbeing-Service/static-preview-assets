import urllib.request, re, html
def get(p):
    r = urllib.request.urlopen('http://172.16.1.19:7420'+p, timeout=8)
    return r.status, r.read().decode('utf8','replace')
for p in ['/queues','/busy','/']:
    st, b = get(p)
    print('====', p, st, len(b))
    if p=='/busy':
        # print text
        t = re.sub(r'\s+',' ', html.unescape(re.sub(r'<[^>]+>',' ', b))).strip()
        print('BUSY_TXT', t[:600])
        continue
    if p=='/':
        t = re.sub(r'\s+',' ', html.unescape(re.sub(r'<[^>]+>',' ', b))).strip()
        print('HOME_TXT', t[:500])
        continue
    # /queues parse
    print('FORMS', re.findall(r'<form[^>]*>', b)[:10])
    print('ACTIONS', re.findall(r'action="([^"]*)"', b)[:20])
    rows = re.findall(r'<tr[^>]*>(.*?)</tr>', b, flags=re.S)
    print('NROWS', len(rows))
    names=[]
    for tr in rows:
        tds = re.findall(r'<td[^>]*>(.*?)</td>', tr, flags=re.S)
        cells=[re.sub(r'\s+',' ', html.unescape(re.sub(r'<[^>]+>',' ', x))).strip() for x in tds]
        cells=[c for c in cells if c]
        if cells: names.append(' | '.join(c[:60] for c in cells))
    print('QROWS', names[:35])
    print('LINKS', [l for l in re.findall(r'href="([^"]+)"', b) if 'queue' in l.lower()][:15])
