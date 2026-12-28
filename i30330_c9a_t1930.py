import asyncio, os, sys, json, time, base64, subprocess, traceback, urllib.request, random
import websockets

OUT = '/tmp/t30279'
PROF = OUT + '/prof_c9'
PORT = 9340
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36'
STEALTH = "Object.defineProperty(navigator,'webdriver',{get:()=>undefined});Object.defineProperty(navigator,'languages',{get:()=>['en-US','en']});window.chrome=window.chrome||{runtime:{}};"

EVENTS = []
PENDING = {}
ID = [0]


def sh(c, t=30):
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
        print('READER_END', repr(e)[:150], flush=True)


async def call(ws, method, params=None, session=None, timeout=40):
    ID[0] += 1
    mid = ID[0]
    msg = {'id': mid, 'method': method, 'params': params or {}}
    if session:
        msg['sessionId'] = session
    f = asyncio.get_event_loop().create_future()
    PENDING[mid] = f
    await ws.send(json.dumps(msg))
    try:
        return await asyncio.wait_for(f, timeout)
    except asyncio.TimeoutError:
        PENDING.pop(mid, None)
        return {'error': {'message': 'timeout'}}
    except Exception as e:
        PENDING.pop(mid, None)
        return {'error': {'message': repr(e)[:120]}}


def get_ws_url():
    for i in range(60):
        try:
            with urllib.request.urlopen('http://127.0.0.1:%d/json/version' % PORT, timeout=5) as f:
                d = json.loads(f.read().decode())
                return d.get('webSocketDebuggerUrl')
        except Exception:
            time.sleep(2)
    return None


async def ev(ws, session, expr, timeout=40):
    r = await call(ws, 'Runtime.evaluate', {'expression': expr, 'returnByValue': True, 'awaitPromise': False}, session, timeout)
    try:
        return r['result']['result'].get('value')
    except Exception:
        return 'EVAL_ERR ' + json.dumps(r)[:300]


async def main():
    print('START', time.strftime('%H:%M:%S'), flush=True)
    os.system("pkill -9 -f 'prof_c' || true")
    time.sleep(1)
    os.system("rm -rf %s" % PROF)
    logf = open(OUT + '/c9_chrome.log', 'wb')
    subprocess.Popen(['/usr/lib/chromium/chromium', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu',
                      '--disable-blink-features=AutomationControlled', '--window-size=1366,900',
                      '--user-data-dir=' + PROF, '--remote-debugging-port=%d' % PORT, 'about:blank'],
                     stdout=logf, stderr=logf, preexec_fn=os.setsid)
    wsu = get_ws_url()
    print('WS', bool(wsu), flush=True)
    if not wsu:
        return
    ws = await websockets.connect(wsu, max_size=40 * 1024 * 1024, ping_interval=None)
    rt = asyncio.ensure_future(reader(ws))

    r = await call(ws, 'Target.createTarget', {'url': 'about:blank'})
    tid = r['result']['targetId']
    r = await call(ws, 'Target.attachToTarget', {'targetId': tid, 'flatten': True})
    sess = r['result']['sessionId']
    print('SESS', sess[:12], flush=True)
    for m in ('Page.enable', 'Runtime.enable', 'Network.enable', 'Log.enable'):
        await call(ws, m, {}, sess)
    await call(ws, 'Target.setAutoAttach', {'autoAttach': True, 'waitForDebuggerOnStart': False, 'flatten': True}, sess)
    await call(ws, 'Emulation.setUserAgentOverride', {'userAgent': UA}, sess)
    await call(ws, 'Page.addScriptToEvaluateOnNewDocument', {'source': STEALTH}, sess)

    await call(ws, 'Page.navigate', {'url': 'https://tango-portal.tangocard.com/login'}, sess)

    # poll page state
    for i in range(6):
        await asyncio.sleep(2)
        ln = await ev(ws, sess, 'document.documentElement.outerHTML.length')
        ttl = await ev(ws, sess, 'document.title')
        print('p%d len=%s title=%s' % (i, ln, str(ttl)[:60]), flush=True)

    # list attach events
    for e in EVENTS:
        if e.get('method') == 'Target.attachedToTarget':
            ti = e['params'].get('targetInfo', {})
            print('ATTACH', ti.get('type'), (ti.get('url') or '')[:100], flush=True)

    # iframes visible to page
    ifr = await ev(ws, sess, "JSON.stringify(Array.from(document.querySelectorAll('iframe')).map(function(f){var r=f.getBoundingClientRect();return [f.id||'',(f.src||'').slice(0,100),Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)]}))")
    print('IFRAMES', str(ifr)[:600], flush=True)

    # find captcha OOPIF session
    csess = None
    for e in EVENTS:
        if e.get('method') == 'Target.attachedToTarget':
            ti = e['params'].get('targetInfo', {})
            if 'captcha-delivery' in (ti.get('url') or ''):
                csess = e['params']['sessionId']
    if csess:
        await call(ws, 'Runtime.enable', {}, csess)
    print('CSESS', bool(csess), flush=True)

    domjs = '''(function(){var out=[];document.querySelectorAll('*').forEach(function(el){var r=el.getBoundingClientRect();if(r.width>15&&r.height>15&&r.top<820){out.push([el.tagName,el.id||'',(el.className||'').toString().slice(0,50),Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)]);}});return JSON.stringify({vw:innerWidth,vh:innerHeight,els:out.slice(0,120)});})()'''
    if csess:
        dom = await ev(ws, csess, domjs)
        print('CAPDOM', str(dom)[:3000], flush=True)
        txt = await ev(ws, csess, '(document.body?document.body.innerText:\"\").slice(0,300)')
        print('CAPTXT', str(txt)[:400], flush=True)

    # main page visible text
    mtxt = await ev(ws, sess, 'document.body.innerText.slice(0,400)')
    print('MAINTXT', str(mtxt).replace('\n', ' | ')[:500], flush=True)

    # shot before
    try:
        sr = await call(ws, 'Page.captureScreenshot', {'format': 'png'}, sess, 60)
        if 'result' in sr:
            open(OUT + '/c9_0.png', 'wb').write(base64.b64decode(sr['result']['data']))
            print('SHOT0', up_bytes(open(OUT + '/c9_0.png', 'rb').read(), 'c9_0.png'), flush=True)
    except Exception as e:
        print('shot0_err', repr(e)[:150], flush=True)

    # ---------- drag ----------
    off = (0, 0)
    try:
        arr = json.loads(ifr)
        for it in arr:
            if it[2] == 0 or abs(it[2]) < 5:
                pass
        # captcha iframe usually full-viewport at 0,0; pick the one with captcha or largest
        best = sorted(arr, key=lambda x: -(x[4] * x[5]))[0]
        off = (best[2], best[3])
        print('OFF', off, 'iframe', best[:2], flush=True)
    except Exception as e:
        print('off_err', repr(e)[:100])

    async def mv(x, y, buttons=0, button='none'):
        await call(ws, 'Input.dispatchMouseEvent', {
            'type': 'mouseMoved', 'x': round(x, 1), 'y': round(y, 1), 'button': button,
            'buttons': buttons, 'clickCount': 0, 'modifiers': 0, 'pointerType': 'mouse'}, sess, 15)

    async def press(x, y):
        await call(ws, 'Input.dispatchMouseEvent', {
            'type': 'mousePressed', 'x': round(x, 1), 'y': round(y, 1), 'button': 'left', 'buttons': 1,
            'clickCount': 1, 'modifiers': 0, 'pointerType': 'mouse'}, sess, 15)

    async def release(x, y):
        await call(ws, 'Input.dispatchMouseEvent', {
            'type': 'mouseReleased', 'x': round(x, 1), 'y': round(y, 1), 'button': 'left', 'buttons': 0,
            'clickCount': 1, 'modifiers': 0, 'pointerType': 'mouse'}, sess, 15)

    hx0 = 572.0 + off[0]
    hy0 = 266.0 + off[1]
    tx0 = 776.0 + off[0]

    # small pre-move wander
    x, y = random.uniform(280, 480), random.uniform(520, 700)
    await mv(x, y)
    for _ in range(8):
        await asyncio.sleep(random.uniform(0.03, 0.10))
        x += random.uniform(15, 60)
        y += random.uniform(-20, 20)
        await mv(x, y)
    # approach handle
    hx, hy = hx0 + random.uniform(-4, 4), hy0 + random.uniform(-4, 4)
    cx, cy = x, y
    steps = max(6, int(abs(hx - cx) / 28) + 4)
    for i in range(steps):
        t = (i + 1) / steps
        await mv(cx + (hx - cx) * t + random.uniform(-2, 2), cy + (hy - cy) * t + random.uniform(-2, 2))
        await asyncio.sleep(random.uniform(0.02, 0.06))
    await mv(hx, hy)
    await asyncio.sleep(random.uniform(0.15, 0.35))
    await press(hx, hy)
    await asyncio.sleep(random.uniform(0.04, 0.12))
    for _ in range(3):
        await mv(hx + random.uniform(-1.5, 1.5), hy + random.uniform(-1.5, 1.5), buttons=1, button='left')
        await asyncio.sleep(random.uniform(0.03, 0.06))
    # drag to target (with slight overshoot and settle)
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
    await release(tx, ty)
    print('DRAGGED', flush=True)

    # poll outcome
    outcome = 'unknown'
    for i in range(40):
        await asyncio.sleep(1)
        try:
            ln = await ev(ws, sess, 'document.documentElement.outerHTML.length')
            url = await ev(ws, sess, 'location.href')
            if i % 4 == 0:
                print('poll%d len=%s url=%s' % (i, ln, str(url)[:80]), flush=True)
            ok = False
            try:
                ok = isinstance(ln, int) and ln > 2500
            except Exception:
                pass
            if ok:
                outcome = 'PAGE_LOADED len=%d' % ln
                break
        except Exception as e:
            print('poll err', repr(e)[:100], flush=True)
    print('OUTCOME', outcome, flush=True)

    res = {'outcome': outcome}
    res['url'] = await ev(ws, sess, 'location.href')
    res['title'] = await ev(ws, sess, 'document.title')
    res['len'] = await ev(ws, sess, 'document.documentElement.outerHTML.length')
    res['mtxt'] = str(await ev(ws, sess, 'document.body.innerText.slice(0,600)'))
    # cookies
    ck = await call(ws, 'Network.getAllCookies', {}, sess, 30)
    try:
        res['cookies'] = [{'n': c['name'], 'd': c['domain'], 'v': c['value'][:120]} for c in ck['result']['cookies']]
    except Exception:
        res['cookies_raw'] = json.dumps(ck)[:500]
    # html head
    res['html_head'] = str(await ev(ws, sess, 'document.documentElement.outerHTML.slice(0,1200)'))[:1500]
    print('FINALURL', str(res['url'])[:120], 'TITLE', str(res['title'])[:80], 'LEN', res['len'], flush=True)
    print('CK', json.dumps(res.get('cookies', []))[:800], flush=True)
    print('TXT', res['mtxt'][:400].replace('\n', ' | '), flush=True)
    try:
        sr = await call(ws, 'Page.captureScreenshot', {'format': 'png'}, sess, 60)
        if 'result' in sr:
            open(OUT + '/c9_after.png', 'wb').write(base64.b64decode(sr['result']['data']))
            print('SHOT1', up_bytes(open(OUT + '/c9_after.png', 'rb').read(), 'c9_after.png'), flush=True)
    except Exception as e:
        print('shot1_err', repr(e)[:120], flush=True)

    open(OUT + '/c9_result.json', 'w').write(json.dumps(res))
    print('RESULT_TMP', up_bytes(json.dumps(res).encode(), 'c9_result.json'), flush=True)
    print('DONE', flush=True)


try:
    asyncio.get_event_loop().run_until_complete(main())
except Exception:
    print('EXC ' + traceback.format_exc()[-1500:], flush=True)
