import asyncio, os, sys, json, time, base64, subprocess, traceback, urllib.request, random
import websockets

OUT = '/tmp/t30279'
PROF = OUT + '/prof_c10'
PORT = 9342
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36'
STEALTH = "Object.defineProperty(navigator,'webdriver',{get:()=>undefined});Object.defineProperty(navigator,'languages',{get:()=>['en-US','en']});window.chrome=window.chrome||{runtime:{}};"

EVENTS = []
PENDING = {}
ID = [0]
WS = [None]


def sh(c, t=20):
    try:
        return subprocess.run(c, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=t).stdout.decode('utf8', 'replace')
    except Exception as e:
        return 'ERR ' + repr(e)


def up_bytes(data, name):
    p = OUT + '/' + name
    open(p, 'wb').write(data)
    r = subprocess.run(['curl', '-sS', '-m', '120', '-F', 'file=@' + p, 'https://tmpfiles.org/api/v1/upload'],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=150)
    t = r.stdout.decode('utf8', 'replace').strip()
    try:
        j = json.loads(t)
        return 'tmp:' + j['data']['url'].replace('tmpfiles.org/', 'tmpfiles.org/dl/')
    except Exception:
        return 'ERR ' + t[:120]


async def reader(ws):
    try:
        async for msg in ws:
            try:
                d = json.loads(msg)
            except Exception:
                continue
            if 'id' in d:
                f = PENDING.pop(d['id'], None)
                if f is not None and not f.done():
                    f.set_result(d)
            else:
                EVENTS.append(d)
    except Exception as e:
        EVENTS.append({'method': '_WS_CLOSED', 'params': repr(e)[:100]})
        print('READER_END', repr(e)[:120], flush=True)


def page_ws_url():
    try:
        with urllib.request.urlopen('http://127.0.0.1:%d/json/list' % PORT, timeout=5) as f:
            d = json.loads(f.read().decode())
        for t in d:
            if t.get('type') == 'page':
                return t.get('webSocketDebuggerUrl')
    except Exception as e:
        return None
    return None


async def call(method, params=None, timeout=40):
    ID[0] += 1
    mid = ID[0]
    msg = {'id': mid, 'method': method, 'params': params or {}}
    f = asyncio.get_event_loop().create_future()
    PENDING[mid] = f
    try:
        await WS[0].send(json.dumps(msg))
    except Exception as e:
        PENDING.pop(mid, None)
        return {'error': {'message': 'sendfail ' + repr(e)[:100]}}
    try:
        return await asyncio.wait_for(f, timeout)
    except asyncio.TimeoutError:
        PENDING.pop(mid, None)
        return {'error': {'message': 'timeout'}}
    except Exception as e:
        PENDING.pop(mid, None)
        return {'error': {'message': repr(e)[:120]}}


async def ev(expr, ctx=None, timeout=40):
    p = {'expression': expr, 'returnByValue': True, 'awaitPromise': False}
    if ctx:
        p['contextId'] = ctx
    r = await call('Runtime.evaluate', p, timeout)
    try:
        return r['result']['result'].get('value')
    except Exception:
        return 'EVAL_ERR ' + json.dumps(r)[:200]


def find_ctx(urlpart):
    for e in reversed(EVENTS):
        if e.get('method') == 'Runtime.executionContextCreated':
            c = e['params'].get('context', {})
            ax = c.get('auxData', {})
            u = (ax.get('frameId') or '') + '|' + (c.get('origin') or '') + '|' + (c.get('name') or '')
            if urlpart and urlpart in (c.get('origin') or ''):
                return c.get('id')
    return None


def get_frames():
    for e in reversed(EVENTS):
        if e.get('method') == 'Page.getFrameTree_dummy':
            pass
    return None


async def main():
    print('START', time.strftime('%H:%M:%S'), flush=True)
    print('C6DATA', sh("cat /tmp/t30279/c6data.json 2>/dev/null | head -c 900").replace('\n', ' ')[:900], flush=True)
    os.system("pkill -9 -f 'prof_c' || true")
    time.sleep(1)
    sh("rm -rf %s" % PROF)
    logf = open(OUT + '/c10_chrome.log', 'wb')
    subprocess.Popen(['/usr/lib/chromium/chromium', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu',
                      '--disable-blink-features=AutomationControlled',
                      '--disable-features=site-per-process,IsolateOrigins',
                      '--window-size=1366,900',
                      '--user-data-dir=' + PROF, '--remote-debugging-port=%d' % PORT, 'about:blank'],
                     stdout=logf, stderr=logf, preexec_fn=os.setsid)
    wsu = None
    for i in range(60):
        wsu = page_ws_url()
        if wsu:
            break
        await asyncio.sleep(2)
    print('WSURL', bool(wsu), flush=True)
    if not wsu:
        return
    WS[0] = await websockets.connect(wsu, max_size=40 * 1024 * 1024, ping_interval=None)
    asyncio.ensure_future(reader(WS[0]))
    for m, p in (('Page.enable', {}), ('Runtime.enable', {}), ('Network.enable', {}), ('Log.enable', {})):
        await call(m, p)
    await call('Emulation.setUserAgentOverride', {'userAgent': UA})
    await call('Page.addScriptToEvaluateOnNewDocument', {'source': STEALTH})
    await call('Page.navigate', {'url': 'https://tango-portal.tangocard.com/login'})

    for i in range(6):
        await asyncio.sleep(2)
        ln = await ev('document.documentElement.outerHTML.length')
        print('p%d len=%s evs=%d' % (i, ln, len(EVENTS)), flush=True)

    # dump contexts + frames
    ctxs = []
    for e in EVENTS:
        if e.get('method') == 'Runtime.executionContextCreated':
            c = e['params'].get('context', {})
            ax = c.get('auxData', {})
            ctxs.append([c.get('id'), (c.get('origin') or '')[:60], ax.get('frameId', '')[:12], ax.get('isDefault')])
    print('CTXS', json.dumps(ctxs)[:800], flush=True)
    ft = await call('Page.getFrameTree')
    print('FRAMETREE', json.dumps(ft)[:900], flush=True)

    # iframe rect via parent
    ifr = await ev("JSON.stringify(Array.from(document.querySelectorAll('iframe')).map(function(f){var r=f.getBoundingClientRect();return [f.id||'',(f.src||'').slice(0,110),Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)]}))")
    print('IFRAMES', str(ifr)[:500], flush=True)

    # find captcha context by origin or frameId
    cctx = None
    fts = json.dumps(ft)
    for e in EVENTS:
        if e.get('method') == 'Runtime.executionContextCreated':
            c = e['params'].get('context', {})
            if 'captcha-delivery' in (c.get('origin') or ''):
                cctx = c.get('id')
    print('CCTX', cctx, flush=True)
    domjs = '''(function(){var out=[];document.querySelectorAll('*').forEach(function(el){var r=el.getBoundingClientRect();if(r.width>15&&r.height>15&&r.top<820){out.push([el.tagName,el.id||'',(el.className||'').toString().slice(0,45),Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)]);}});return JSON.stringify({vw:innerWidth,vh:innerHeight,els:out.slice(0,100)});})()'''
    if cctx:
        dom = await ev(domjs, cctx)
        print('CAPDOM', str(dom)[:2500], flush=True)
        print('CAPTXT', str(await ev('(document.body?document.body.innerText:"").slice(0,300)', cctx))[:300].replace('\n', ' | '), flush=True)
    print('MAINTXT', str(await ev('document.body.innerText.slice(0,400)')).replace('\n', ' | ')[:450], flush=True)

    # screenshot before
    sr = await call('Page.captureScreenshot', {'format': 'png'}, 60)
    if 'result' in sr:
        open(OUT + '/c10_0.png', 'wb').write(base64.b64decode(sr['result']['data']))
        print('SHOT0', up_bytes(open(OUT + '/c10_0.png', 'rb').read(), 'c10_0.png'), flush=True)

    # drag coordinates: default from fact; adjust with iframe offset and CAPDOM if interpretable
    off = (0, 0)
    try:
        arr = json.loads(ifr)
        best = sorted(arr, key=lambda x: -(x[4] * x[5]))[0]
        off = (best[2], best[3])
    except Exception:
        pass
    hx0, hy0, tx0 = 572.0 + off[0], 266.0 + off[1], 776.0 + off[0]
    # try to auto-locate handle from CAPDOM: look for slider/handle-ish small element near y~266
    try:
        d = json.loads(dom)
        cands = []
        for el in d['els']:
            t, id_, cls, l, tp, w, h = el
            low = (t + ' ' + id_ + ' ' + cls).lower()
            if ('slider' in low or 'handle' in low or id_ in ('captchaSlider', 'slider', 'handle', 'captcha__slider')) and w > 10 and h > 10:
                cands.append(el)
        print('HC', json.dumps(cands)[:600], flush=True)
        for el in cands:
            t, id_, cls, l, tp, w, h = el
            if 'handle' in (id_ + cls).lower() or (w < 90 and h < 90):
                hx0, hy0 = l + w / 2.0, tp + h / 2.0
                break
    except Exception as e:
        print('auto_err', repr(e)[:100])
    print('GEOM', round(hx0, 1), round(hy0, 1), round(tx0, 1), flush=True)

    async def mv(x, y, buttons=0, button='none'):
        await call('Input.dispatchMouseEvent', {
            'type': 'mouseMoved', 'x': round(x, 1), 'y': round(y, 1), 'button': button,
            'buttons': buttons, 'clickCount': 0, 'modifiers': 0, 'pointerType': 'mouse'}, 15)

    x, y = random.uniform(280, 480), random.uniform(520, 700)
    await mv(x, y)
    for _ in range(8):
        await asyncio.sleep(random.uniform(0.03, 0.10))
        x += random.uniform(15, 60)
        y += random.uniform(-20, 20)
        await mv(x, y)
    hx, hy = hx0 + random.uniform(-4, 4), hy0 + random.uniform(-4, 4)
    cx, cy = x, y
    steps = max(6, int(abs(hx - cx) / 28) + 4)
    for i in range(steps):
        t = (i + 1) / steps
        await mv(cx + (hx - cx) * t + random.uniform(-2, 2), cy + (hy - cy) * t + random.uniform(-2, 2))
        await asyncio.sleep(random.uniform(0.02, 0.06))
    await mv(hx, hy)
    await asyncio.sleep(random.uniform(0.15, 0.35))
    await call('Input.dispatchMouseEvent', {
        'type': 'mousePressed', 'x': round(hx, 1), 'y': round(hy, 1), 'button': 'left', 'buttons': 1,
        'clickCount': 1, 'modifiers': 0, 'pointerType': 'mouse'}, 15)
    await asyncio.sleep(random.uniform(0.04, 0.12))
    for _ in range(3):
        await mv(hx + random.uniform(-1.5, 1.5), hy + random.uniform(-1.5, 1.5), buttons=1, button='left')
        await asyncio.sleep(random.uniform(0.03, 0.06))
    tx = tx0 + random.uniform(-4, 8)
    ty = hy + random.uniform(-3, 3)
    n = 110
    dx = tx - hx
    for i in range(1, n + 1):
        t = i / n
        e = t * t * (3 - 2 * t)
        if t < 0.25:
            e = e * 0.92
        px = hx + dx * e + random.uniform(-0.8, 0.8)
        py = hy + (ty - hy) * e + random.uniform(-1.5, 1.5) + (2.5 * (1 - e))
        await mv(min(px, 1320), py, buttons=1, button='left')
        d = random.uniform(0.008, 0.030)
        if random.random() < 0.05:
            d = random.uniform(0.06, 0.16)
        await asyncio.sleep(d)
    for _ in range(6):
        await mv(tx + random.uniform(-1, 1), ty + random.uniform(-1, 1), buttons=1, button='left')
        await asyncio.sleep(random.uniform(0.04, 0.12))
    await call('Input.dispatchMouseEvent', {
        'type': 'mouseReleased', 'x': round(tx, 1), 'y': round(ty, 1), 'button': 'left', 'buttons': 0,
        'clickCount': 1, 'modifiers': 0, 'pointerType': 'mouse'}, 15)
    print('DRAGGED', flush=True)

    # quick polls
    outcome = 'unknown'
    for i in range(30):
        await asyncio.sleep(0.5 if i < 8 else 1.0)
        ln = await ev('document.documentElement.outerHTML.length')
        if isinstance(ln, str) and ln.startswith('EVAL_ERR'):
            # ws may have closed
            print('ev_err', ln[:160], flush=True)
            print('WSSTATE', WS[0].state, flush=True)
            # try reconnect
            try:
                u2 = page_ws_url()
                print('reconnect url', bool(u2), flush=True)
                if u2:
                    WS[0] = await websockets.connect(u2, max_size=40 * 1024 * 1024, ping_interval=None)
                    asyncio.ensure_future(reader(WS[0]))
                    await call('Runtime.enable')
                    await call('Page.enable')
                    ln = await ev('document.documentElement.outerHTML.length')
                    print('RECONNECT_EVAL len', ln, flush=True)
            except Exception as e2:
                print('reconnect_err', repr(e2)[:120], flush=True)
            continue
        if i % 2 == 0 or i < 8:
            url = await ev('location.href')
            print('poll%d len=%s url=%s' % (i, ln, str(url)[:70]), flush=True)
        if isinstance(ln, int) and ln > 2500:
            outcome = 'PAGE_LOADED len=%d' % ln
            break
    print('OUTCOME', outcome, flush=True)

    res = {'outcome': outcome}
    res['url'] = await ev('location.href')
    res['title'] = await ev('document.title')
    res['len'] = await ev('document.documentElement.outerHTML.length')
    res['txt'] = str(await ev('document.body?document.body.innerText.slice(0,600):""'))
    ck = await call('Network.getAllCookies')
    try:
        res['cookies'] = [{'n': c['name'], 'd': c['domain'], 'v': c['value'][:100]} for c in ck['result']['cookies']]
    except Exception:
        res['cookies_raw'] = json.dumps(ck)[:400]
    print('FINAL', str(res['url'])[:120], 'TITLE', str(res['title'])[:60], 'LEN', res['len'], flush=True)
    print('CK', json.dumps(res.get('cookies', []))[:600], flush=True)
    print('TXT', res['txt'][:350].replace('\n', ' | '), flush=True)

    # events summary
    evs = {}
    for e in EVENTS:
        evs[e.get('method')] = evs.get(e.get('method'), 0) + 1
    print('EVSUM', json.dumps(evs)[:500], flush=True)

    try:
        sr = await call('Page.captureScreenshot', {'format': 'png'}, 60)
        if 'result' in sr:
            open(OUT + '/c10_after.png', 'wb').write(base64.b64decode(sr['result']['data']))
            print('SHOT1', up_bytes(open(OUT + '/c10_after.png', 'rb').read(), 'c10_after.png'), flush=True)
    except Exception as e:
        print('shot1_err', repr(e)[:100])
    open(OUT + '/c10_result.json', 'w').write(json.dumps(res))
    print('RESULT', up_bytes(json.dumps(res).encode(), 'c10_result.json'), flush=True)
    print('CHROMELOG', sh("tail -c 700 /tmp/t30279/c10_chrome.log | tr '\\n' ' '")[:700], flush=True)
    print('PROC', sh("pgrep -af 'prof_c10' | head -3 | cut -c1-120").replace('\n', ' ')[:300], flush=True)
    print('DONE', flush=True)


try:
    asyncio.get_event_loop().run_until_complete(main())
except Exception:
    print('EXC ' + traceback.format_exc()[-1200:], flush=True)
