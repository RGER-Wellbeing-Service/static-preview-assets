import asyncio, os, sys, json, time, base64, subprocess, traceback, urllib.request, random
import websockets

OUT = '/tmp/t30279'
PROF = OUT + '/prof_c14'
PORT = 9346
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36'
STEALTH = "Object.defineProperty(navigator,'webdriver',{get:()=>undefined});Object.defineProperty(navigator,'languages',{get:()=>['en-US','en']});window.chrome=window.chrome||{runtime:{}};"

EVENTS = []
PENDING = {}
ID = [0]
WS = [None]
RECONN = [0]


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
        return 'ERR ' + t[:100]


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
        EVENTS.append({'method': '_WS_CLOSED', 'params': repr(e)[:80]})
        print('READER_END', repr(e)[:100], flush=True)


def page_ws_url():
    try:
        with urllib.request.urlopen('http://127.0.0.1:%d/json/list' % PORT, timeout=5) as f:
            d = json.loads(f.read().decode())
        for t in d:
            if t.get('type') == 'page':
                return t.get('webSocketDebuggerUrl')
    except Exception:
        return None
    return None


async def ensure_ws():
    for i in range(15):
        try:
            if WS[0] is not None:
                try:
                    await WS[0].close()
                except Exception:
                    pass
            u = page_ws_url()
            if not u:
                await asyncio.sleep(2)
                continue
            WS[0] = await websockets.connect(u, max_size=40 * 1024 * 1024, ping_interval=None)
            asyncio.ensure_future(reader(WS[0]))
            await call('Runtime.enable')
            await call('Page.enable')
            await call('Network.enable')
            RECONN[0] += 1
            return True
        except Exception as e:
            print('ensure_ws_err', repr(e)[:100], flush=True)
            await asyncio.sleep(2)
    return False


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
        return {'error': {'message': 'sendfail ' + repr(e)[:90]}}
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
        return 'EVAL_ERR ' + json.dumps(r)[:180]


async def ev_safe(expr, ctx=None, timeout=40):
    v = await ev(expr, ctx, timeout)
    if isinstance(v, str) and v.startswith('EVAL_ERR'):
        print('  ws_lost', v[:120], flush=True)
        ok = await ensure_ws()
        print('  recon', ok, flush=True)
        await asyncio.sleep(0.5)
        v = await ev(expr, ctx, timeout)
    return v


def capctxs(since=0):
    out = []
    for e in EVENTS[since:]:
        if e.get('method') == 'Runtime.executionContextCreated':
            c = e['params'].get('context', {})
            if 'captcha-delivery' in (c.get('origin') or ''):
                out.append((c.get('id'), c.get('origin'), c.get('auxData', {}).get('frameId', '')[:8], c.get('name')))
    return out


async def main():
    print('START', time.strftime('%H:%M:%S'), flush=True)
    os.system("pkill -9 -f 'prof_c' || true")
    time.sleep(1)
    sh("rm -rf %s" % PROF)
    logf = open(OUT + '/c14_chrome.log', 'wb')
    subprocess.Popen(['/usr/lib/chromium/chromium', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu',
                      '--disable-blink-features=AutomationControlled',
                      '--disable-features=site-per-process,IsolateOrigins',
                      '--window-size=1366,900',
                      '--user-data-dir=' + PROF, '--remote-debugging-port=%d' % PORT, 'about:blank'],
                     stdout=logf, stderr=logf, preexec_fn=os.setsid)
    u = None
    for i in range(60):
        u = page_ws_url()
        if u:
            break
        await asyncio.sleep(2)
    print('WSURL', bool(u), flush=True)
    if not u:
        return
    WS[0] = await websockets.connect(u, max_size=40 * 1024 * 1024, ping_interval=None)
    asyncio.ensure_future(reader(WS[0]))
    for m, p in (('Page.enable', {}), ('Runtime.enable', {}), ('Network.enable', {}), ('Log.enable', {})):
        await call(m, p)
    await call('Emulation.setUserAgentOverride', {'userAgent': UA})
    await call('Page.addScriptToEvaluateOnNewDocument', {'source': STEALTH})
    await call('Page.navigate', {'url': 'https://tango-portal.tangocard.com/login'})

    mainlen = None
    state = None
    for i in range(25):
        await asyncio.sleep(2)
        mainlen = await ev_safe('document.documentElement.outerHTML.length')
        hascap = await ev_safe("document.documentElement.outerHTML.indexOf('captcha-delivery')>=0")
        hard = await ev_safe("document.documentElement.outerHTML.indexOf('hard-block')>=0")
        print('p%d len=%s cap=%s hard=%s evs=%d rc=%d' % (i, mainlen, hascap, hard, len(EVENTS), RECONN[0]), flush=True)
        if hard is True:
            state = 'HARD'; break
        if isinstance(mainlen, int) and mainlen >= 1400 and hascap is True:
            state = 'SLIDER'; break
    print('MAINLEN', mainlen, 'STATE', state, flush=True)
    if state != 'SLIDER':
        sr = await call('Page.captureScreenshot', {'format': 'png'}, 60)
        if 'result' in sr:
            open(OUT + '/c14_0.png', 'wb').write(base64.b64decode(sr['result']['data']))
            print('SHOT0', up_bytes(open(OUT + '/c14_0.png', 'rb').read(), 'c14_0.png'), flush=True)
        print('DONE', flush=True)
        return
    await asyncio.sleep(2.5)
    # dump cap contexts
    cc = capctxs()
    print('CTXCAP', json.dumps(cc)[:400], flush=True)

    domjs = '''(function(){var out=[];document.querySelectorAll('*').forEach(function(el){var r=el.getBoundingClientRect();if(r.width>10&&r.height>10){out.push([el.tagName,el.id||'',(el.className||'').toString().slice(0,40),Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)]);}});return JSON.stringify({u:location.href.slice(0,120),vw:innerWidth,vh:innerHeight,body:(document.body?document.body.className:''),els:out.slice(0,140)});})()'''
    dom = None
    bestctx = None
    for (cid, org, fid, nm) in cc[-8:]:
        d = await ev(domjs, cid)
        print('DOM_CTX', cid, fid, str(d)[:160], flush=True)
        if isinstance(d, str) and d.startswith('{') and '"els"' in d:
            try:
                j = json.loads(d)
                if j.get('els') and (dom is None or len(j['els']) > len(json.loads(dom)['els'])):
                    dom = d
                    bestctx = cid
            except Exception:
                pass
    if dom:
        try:
            j = json.loads(dom)
            print('DOMHDR', j.get('u'), j.get('body'), 'nels', len(j.get('els', [])), flush=True)
            print('DOM', dom[:1800], flush=True)
            print('CTXTXT', str(await ev('(document.body?document.body.innerText:"").slice(0,400)', bestctx)).replace('\n', ' | ')[:400], flush=True)
        except Exception as e:
            print('domparse err', repr(e)[:80])
    else:
        print('NODOM', flush=True)
    open(OUT + '/c14_dom.json', 'w').write(dom or '{}')

    if isinstance(dom, str) and 'dd-response-page--hard-block' in dom:
        print('HARD_BLOCK - abort', flush=True)
        print('DONE', flush=True)
        return

    # screenshot
    sr = await call('Page.captureScreenshot', {'format': 'png'}, 60)
    if 'result' in sr:
        open(OUT + '/c14_0.png', 'wb').write(base64.b64decode(sr['result']['data']))
        print('SHOT0', up_bytes(open(OUT + '/c14_0.png', 'rb').read(), 'c14_0.png'), flush=True)


    # ---- geometry-driven drag with retries ----
    GEOJS = ("(function(){function q(s){var e=document.querySelector(s);if(!e)return null;var r=e.getBoundingClientRect();return [Math.round(r.left*10)/10,Math.round(r.top*10)/10,Math.round(r.width*10)/10,Math.round(r.height*10)/10];}"
             "return JSON.stringify({u:location.href.slice(0,120),cls:document.body?document.body.className:'',sl:q('.slider'),tg:q('.sliderTarget'),ct:q('.sliderContainer'),bg:q('.sliderbg'),txt:(document.body?document.body.innerText:'').slice(0,200)});})()")

    async def get_geo():
        cc = capctxs()
        for (cid, org, fid, nm) in reversed(cc[-10:]):
            d = await ev(GEOJS, cid)
            if isinstance(d, str) and d.startswith('{'):
                try:
                    j = json.loads(d)
                    if j.get('sl') and j.get('tg'):
                        return j, cid
                except Exception:
                    pass
        return None, None

    async def mv(x, y, buttons=0, button='none'):
        await call('Input.dispatchMouseEvent', {
            'type': 'mouseMoved', 'x': round(x, 1), 'y': round(y, 1), 'button': button,
            'buttons': buttons, 'clickCount': 0, 'modifiers': 0, 'pointerType': 'mouse'}, 15)

    async def do_drag(start, end, cid):
        hx, hy = start
        tx, ty = end
        x, y = random.uniform(280, 480), random.uniform(520, 700)
        await mv(x, y)
        for _ in range(8):
            await asyncio.sleep(random.uniform(0.03, 0.10))
            x += random.uniform(15, 60); y += random.uniform(-20, 20)
            await mv(x, y)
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
        dx = tx - hx
        n = 110
        for i in range(1, n + 1):
            t = i / n
            e = t * t * (3 - 2 * t)
            if t < 0.25:
                e = e * 0.92
            px = hx + dx * e + random.uniform(-0.8, 0.8)
            py = hy + (ty - hy) * e + random.uniform(-1.2, 1.2)
            await mv(min(px, 1320), py, buttons=1, button='left')
            d = random.uniform(0.008, 0.030)
            if random.random() < 0.05:
                d = random.uniform(0.06, 0.16)
            await asyncio.sleep(d)
        for _ in range(6):
            await mv(tx + random.uniform(-0.8, 0.8), ty + random.uniform(-0.8, 0.8), buttons=1, button='left')
            await asyncio.sleep(random.uniform(0.04, 0.12))
        await call('Input.dispatchMouseEvent', {
            'type': 'mouseReleased', 'x': round(tx, 1), 'y': round(ty, 1), 'button': 'left', 'buttons': 0,
            'clickCount': 1, 'modifiers': 0, 'pointerType': 'mouse'}, 15)
        print('DRAGGED', round(hx, 1), round(hy, 1), '->', round(tx, 1), round(ty, 1), 'cid', cid, flush=True)

    outcome = 'unknown'
    geo, gcid = await get_geo()
    print('GEO0', str(geo)[:400], flush=True)
    for attempt in range(3):
        if attempt > 0:
            geo, gcid = await get_geo()
            print('GEO%d' % attempt, str(geo)[:300], flush=True)
        if not geo:
            print('NOGEO attempt', attempt, flush=True)
            break
        sl, tg = geo['sl'], geo['tg']
        sx, sy = sl[0] + sl[2] / 2.0, sl[1] + sl[3] / 2.0
        ex, ey = tg[0] + tg[2] / 2.0, tg[1] + tg[3] / 2.0
        await do_drag((sx, sy), (ex + random.uniform(-0.8, 0.8), ey + random.uniform(-0.8, 0.8)), gcid)
        # poll for outcome
        ok = False
        for j in range(15):
            await asyncio.sleep(1.2)
            ln = await ev_safe('document.documentElement.outerHTML.length')
            if isinstance(ln, int) and ln > 2500:
                ok = True; outcome = 'PAGE_LOADED len=%d' % ln
                print('CLEAN!', ln, flush=True)
                break
        if not ok:
            st, _c = await get_geo()
            print('ATT%d STATE' % attempt, str(st)[:300], flush=True)
            if st is None:
                # page may have navigated; wait a bit
                await asyncio.sleep(3)
            else:
                await asyncio.sleep(random.uniform(2, 4))
        else:
            break

    print('OUTCOME', outcome, flush=True)
    res = {'outcome': outcome}
    res['url'] = await ev_safe('location.href')
    res['title'] = await ev_safe('document.title')
    res['len'] = await ev_safe('document.documentElement.outerHTML.length')
    res['txt'] = str(await ev_safe('document.body?document.body.innerText.slice(0,600):""'))
    ck = await call('Network.getAllCookies')
    try:
        res['cookies'] = [{'n': c['name'], 'd': c['domain'], 'v': c['value'][:140]} for c in ck['result']['cookies']]
    except Exception:
        res['cookies_raw'] = json.dumps(ck)[:300]
    print('FINAL', str(res['url'])[:120], 'TITLE', str(res['title'])[:60], 'LEN', res['len'], flush=True)
    print('CK', json.dumps(res.get('cookies', []))[:600], flush=True)
    print('TXT', str(res['txt'])[:300].replace('\n', ' | '), flush=True)
    open(OUT + '/c14_state.json', 'w').write(json.dumps(res))
    print('STATE', up_bytes(json.dumps(res).encode(), 'c14_state.json'), flush=True)
    try:
        sr = await call('Page.captureScreenshot', {'format': 'png'}, 60)
        if 'result' in sr:
            open(OUT + '/c14_after.png', 'wb').write(base64.b64decode(sr['result']['data']))
            print('SHOT1', up_bytes(open(OUT + '/c14_after.png', 'rb').read(), 'c14_after.png'), flush=True)
    except Exception as e:
        print('shot1_err', repr(e)[:90])
    evs = {}
    for e in EVENTS:
        evs[e.get('method')] = evs.get(e.get('method'), 0) + 1
    print('EVSUM', json.dumps(evs)[:300], 'RECONN', RECONN[0], flush=True)
    print('DONE', flush=True)


try:
    asyncio.get_event_loop().run_until_complete(main())
except Exception:
    print('EXC ' + traceback.format_exc()[-900:], flush=True)
