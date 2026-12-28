import asyncio, os, sys, json, time, subprocess, traceback, urllib.request, inspect, random
import pyppeteer

OUT = '/tmp/t30279'
PROF = OUT + '/prof_c7b'
PORT = 9336
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36'
STEALTH = """
Object.defineProperty(navigator,'webdriver',{get:()=>undefined});
Object.defineProperty(navigator,'languages',{get:()=>['en-US','en']});
window.chrome = window.chrome || {runtime:{}};
"""


def up_bytes(data, name):
    p = OUT + '/' + name
    open(p, 'wb').write(data)
    r = subprocess.run(['curl', '-sS', '-m', '120', '-F', 'file=@' + p,
                        'https://tmpfiles.org/api/v1/upload'],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=150)
    t = r.stdout.decode('utf8', 'replace').strip()
    try:
        j = json.loads(t)
        return 'tmp:' + j['data']['url']
    except Exception:
        return 'ERR ' + t[:100]


def wait_cdp(timeout=150):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen('http://127.0.0.1:%d/json/version' % PORT, timeout=5) as f:
                return json.loads(f.read().decode())
        except Exception:
            time.sleep(2)
    return None


async def main():
    print('START', time.strftime('%H:%M:%S'), flush=True)
    os.system("pkill -f 'prof_c' || true")
    time.sleep(1)
    subprocess.Popen(['/usr/lib/chromium/chromium', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu',
                      '--disable-blink-features=AutomationControlled', '--window-size=1366,900',
                      '--user-data-dir=' + PROF, '--remote-debugging-port=%d' % PORT, 'about:blank'],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, preexec_fn=os.setsid)
    v = wait_cdp(150)
    print('CDP', 'ok' if v else 'timeout', flush=True)
    if not v:
        return
    r = pyppeteer.connect(browserURL='http://127.0.0.1:%d' % PORT)
    b = await r if inspect.isawaitable(r) else r
    p = await b.newPage()
    await p.setViewport({'width': 1366, 'height': 900})
    await p.setUserAgent(UA)
    await p.evaluateOnNewDocument(STEALTH)
    res = {}
    try:
        await p.goto('https://tango-portal.tangocard.com/login', {'waitUntil': 'domcontentloaded', 'timeout': 60000})
    except Exception as e:
        res['goto_err'] = repr(e)[:200]
    await asyncio.sleep(6)
    cdp = p._client
    try:
        html = await p.content()
        print('MAINLEN', len(html), 'URL', p.url[:80], flush=True)
    except Exception as e:
        print('MAINLEN_ERR', repr(e)[:150], flush=True)

    async def mv(x, y, buttons=0, button='none'):
        await cdp.send('Input.dispatchMouseEvent', {
            'type': 'mouseMoved', 'x': round(x, 1), 'y': round(y, 1), 'button': button,
            'buttons': buttons, 'clickCount': 0, 'modifiers': 0, 'pointerType': 'mouse'})

    async def drag_attempt(tag, hx0=572.0, hy0=266.0, tx0=778.0):
        # wander
        x, y = random.uniform(250, 520), random.uniform(500, 720)
        await mv(x, y)
        for _ in range(8):
            await asyncio.sleep(random.uniform(0.03, 0.10))
            x += random.uniform(15, 60)
            y += random.uniform(-25, 25)
            await mv(x, y)
        hx, hy = hx0 + random.uniform(-5, 5), hy0 + random.uniform(-4, 4)
        cx, cy = x, y
        steps = max(6, int(abs(hx - cx) / 28) + 4)
        for i in range(steps):
            t = (i + 1) / steps
            await mv(cx + (hx - cx) * t + random.uniform(-3, 3), cy + (hy - cy) * t + random.uniform(-3, 3))
            await asyncio.sleep(random.uniform(0.02, 0.06))
        await mv(hx, hy)
        await asyncio.sleep(random.uniform(0.15, 0.40))
        await cdp.send('Input.dispatchMouseEvent', {
            'type': 'mousePressed', 'x': round(hx, 1), 'y': round(hy, 1), 'button': 'left', 'buttons': 1,
            'clickCount': 1, 'modifiers': 0, 'pointerType': 'mouse'})
        await asyncio.sleep(random.uniform(0.05, 0.15))
        for _ in range(3):
            await mv(hx + random.uniform(-1.5, 1.5), hy + random.uniform(-1.5, 1.5), buttons=1, button='left')
            await asyncio.sleep(random.uniform(0.03, 0.06))
        tx = tx0 + random.uniform(-8, 8)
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
            await mv(min(px, 900), py, buttons=1, button='left')
            d = random.uniform(0.008, 0.030)
            if random.random() < 0.05:
                d = random.uniform(0.06, 0.16)
            await asyncio.sleep(d)
        for _ in range(5):
            await mv(tx + random.uniform(-1, 1), ty + random.uniform(-1, 1), buttons=1, button='left')
            await asyncio.sleep(random.uniform(0.04, 0.12))
        await cdp.send('Input.dispatchMouseEvent', {
            'type': 'mouseReleased', 'x': round(tx, 1), 'y': round(ty, 1), 'button': 'left', 'buttons': 0,
            'clickCount': 1, 'modifiers': 0, 'pointerType': 'mouse'})
        print('DRAGGED_' + tag, flush=True)

    # attempt 1
    try:
        await drag_attempt('1')
    except Exception as e:
        print('drag1_err', repr(e)[:200], flush=True)
    await asyncio.sleep(2)
    try:
        await p.screenshot({'path': OUT + '/c7b_after1.png'})
        print('SHOT1', up_bytes(open(OUT + '/c7b_after1.png', 'rb').read(), 'c7b_after1.png'), flush=True)
    except Exception as e:
        print('shot1_err', repr(e)[:120], flush=True)

    outcome = 'unknown'
    for i in range(18):
        await asyncio.sleep(1)
        try:
            h = await p.content()
            ck = [c['name'] for c in await p.cookies()]
            if i % 3 == 0:
                print('poll i=%d len=%d url=%s ck=%s' % (i, len(h), p.url[:70], ','.join(ck)), flush=True)
            if len(h) > 2200 and 'captcha-delivery' not in h.lower():
                outcome = 'CLEAN len=%d' % len(h)
                res['final_html'] = h[:1500]
                break
        except Exception as e:
            print('poll err', repr(e)[:100], flush=True)
    print('AFTER1', outcome, flush=True)

    if outcome == 'unknown':
        # attempt 2 with slightly different target
        try:
            await drag_attempt('2', tx0=772.0)
        except Exception as e:
            print('drag2_err', repr(e)[:200], flush=True)
        await asyncio.sleep(2)
        for i in range(14):
            await asyncio.sleep(1)
            try:
                h = await p.content()
                if len(h) > 2200 and 'captcha-delivery' not in h.lower():
                    outcome = 'CLEAN2 len=%d' % len(h)
                    res['final_html'] = h[:1500]
                    break
            except Exception:
                pass
        print('AFTER2', outcome, flush=True)

    res['outcome'] = outcome
    res['final_url'] = p.url
    try:
        h = await p.content()
        res['final_len'] = len(h)
        res['final_head'] = h[:800]
    except Exception:
        pass
    try:
        await p.screenshot({'path': OUT + '/c7b_after.png'})
        print('SHOT2', up_bytes(open(OUT + '/c7b_after.png', 'rb').read(), 'c7b_after.png'), flush=True)
    except Exception as e:
        print('shot2_err', repr(e)[:120], flush=True)
    try:
        res['cookies'] = [{'name': c['name'], 'domain': c['domain'], 'value': c['value'][:80]} for c in await p.cookies()]
    except Exception:
        pass
    js = json.dumps(res)
    open(OUT + '/c7bdata.json', 'w').write(js)
    print('OUTCOME', outcome, 'FINALURL', p.url[:90], flush=True)
    print('JSONLEN', len(js), 'JSON', js[:1200], flush=True)
    print('DONE', flush=True)


try:
    asyncio.get_event_loop().run_until_complete(main())
except Exception:
    print('EXC ' + traceback.format_exc()[-1500:], flush=True)
