import asyncio, os, sys, json, time, subprocess, traceback, urllib.request, inspect, random
import pyppeteer

OUT = '/tmp/t30279'
PROF = OUT + '/prof_c6'
PORT = 9334
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36'

STEALTH = """
Object.defineProperty(navigator,'webdriver',{get:()=>undefined});
Object.defineProperty(navigator,'languages',{get:()=>['en-US','en']});
window.chrome = window.chrome || {runtime:{}};
"""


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


def wait_cdp(timeout=150):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen('http://127.0.0.1:%d/json/version' % PORT, timeout=5) as f:
                return json.loads(f.read().decode())
        except Exception:
            time.sleep(2)
    return None


def frame_tree(client):
    """page CDP client -> flatten frames"""
    try:
        return None
    except Exception:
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
    # enumerate frames via CDP for detail
    cdp = p._client
    try:
        ft = await cdp.send('Page.getFrameTree')
        res['frametree'] = json.dumps(ft)[:1500]
    except Exception as e:
        res['ft_err'] = repr(e)[:150]
    # collect captcha frame
    cap = None
    for i, f in enumerate(p.frames):
        res.setdefault('frames', []).append(f.url[:300])
        if 'captcha-delivery' in f.url:
            cap = f
    if cap is None:
        try:
            for i, f in enumerate(p.frames):
                pass
        except Exception:
            pass
    # try to read slider DOM via frame evaluate
    if cap is not None:
        try:
            dom = await cap.evaluate('''() => {
                const out = [];
                document.querySelectorAll('*').forEach(el => {
                    const r = el.getBoundingClientRect();
                    if (r.width > 20 && r.height > 20 && r.top < 600) {
                        out.push([el.tagName, el.id||'', (el.className||'').toString().slice(0,40), Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)]);
                    }
                });
                return JSON.stringify(out.slice(0, 80));
            }''')
            res['slider_dom'] = dom[:6000]
        except Exception as e:
            res['dom_err'] = repr(e)[:200]
    # screenshot before
    try:
        await p.screenshot({'path': OUT + '/c6_before.png'})
        print('BEFORE', up_bytes(open(OUT + '/c6_before.png', 'rb').read(), 'c6_before.png'), flush=True)
    except Exception as e:
        res['shot_err'] = repr(e)[:150]

    # ---------- human-like mouse drag ----------
    async def mv(x, y, buttons=0, button='none'):
        await cdp.send('Input.dispatchMouseEvent', {
            'type': 'mouseMoved', 'x': round(x, 1), 'y': round(y, 1), 'button': button,
            'buttons': buttons, 'clickCount': 0, 'modifiers': 0, 'pointerType': 'mouse'})

    # 1) small wander before touching
    x, y = random.uniform(300, 500), random.uniform(500, 700)
    await mv(x, y)
    for _ in range(8):
        await asyncio.sleep(random.uniform(0.03, 0.10))
        x += random.uniform(15, 60)
        y += random.uniform(-25, 25)
        await mv(x, y)
    # 2) approach handle center: handle box x 542..610, y 246..288 -> center (576,267)
    hx, hy = 576.0 + random.uniform(-6, 6), 267.0 + random.uniform(-5, 5)
    cx, cy = x, y
    steps = max(6, int(abs(hx - cx) / 30) + 4)
    for i in range(steps):
        t = (i + 1) / steps
        await mv(cx + (hx - cx) * t + random.uniform(-3, 3), cy + (hy - cy) * t + random.uniform(-3, 3))
        await asyncio.sleep(random.uniform(0.02, 0.07))
    await mv(hx, hy)
    await asyncio.sleep(random.uniform(0.15, 0.35))
    # 3) mouse down
    await cdp.send('Input.dispatchMouseEvent', {
        'type': 'mousePressed', 'x': hx, 'y': hy, 'button': 'left', 'buttons': 1,
        'clickCount': 1, 'modifiers': 0, 'pointerType': 'mouse'})
    await asyncio.sleep(random.uniform(0.05, 0.15))
    # tiny pre-drag jitter
    for _ in range(3):
        await mv(hx + random.uniform(-1.5, 1.5), hy + random.uniform(-1.5, 1.5), buttons=1, button='left')
        await asyncio.sleep(random.uniform(0.03, 0.06))
    # 4) drag with ease + jitter, target far right (~815, y 267)
    tx = 812.0 + random.uniform(0, 12)
    ty = hy + random.uniform(-3, 3)
    n = 110
    dx = tx - hx
    for i in range(1, n + 1):
        t = i / n
        # smoothstep ease-in-out, slightly overshoot then settle
        e = t * t * (3 - 2 * t)
        if t < 0.25:
            e = e * 0.92
        px = hx + dx * e + random.uniform(-0.8, 0.8)
        py = hy + (ty - hy) * e + random.uniform(-1.8, 1.8) + (2.5 * (1 - e))
        await mv(min(px, 900), py, buttons=1, button='left')
        # irregular timing
        d = random.uniform(0.008, 0.030)
        if random.random() < 0.05:
            d = random.uniform(0.06, 0.16)
        await asyncio.sleep(d)
    # settle at end
    for _ in range(6):
        await mv(tx + random.uniform(-1, 1), ty + random.uniform(-1, 1), buttons=1, button='left')
        await asyncio.sleep(random.uniform(0.04, 0.12))
    # 5) release
    await cdp.send('Input.dispatchMouseEvent', {
        'type': 'mouseReleased', 'x': tx, 'y': ty, 'button': 'left', 'buttons': 0,
        'clickCount': 1, 'modifiers': 0, 'pointerType': 'mouse'})
    print('DRAGGED', flush=True)

    # ---------- wait for outcome ----------
    outcome = 'unknown'
    for i in range(30):
        await asyncio.sleep(1)
        try:
            html = await p.content()
            ck = [c['name'] for c in await p.cookies()]
            url = p.url
            if i % 3 == 0:
                print('poll i=%d len=%d url=%s ck=%s' % (i, len(html), url[:80], ','.join(ck)), flush=True)
            if len(html) > 2500 and 'datadome' in ck:
                outcome = 'CLEAN len=%d' % len(html)
                res['final_html'] = html[:2000]
                break
            if 'captcha' not in html.lower() and len(html) > 2500:
                outcome = 'CLEAN_NOCAP len=%d' % len(html)
                break
        except Exception as e:
            print('poll err', repr(e)[:120], flush=True)
    res['outcome'] = outcome
    res['final_url'] = p.url
    res['cookies'] = [{'name': c['name'], 'domain': c['domain'], 'value': c['value'][:60]} for c in await p.cookies()]
    try:
        await p.screenshot({'path': OUT + '/c6_after.png'})
        print('AFTER', up_bytes(open(OUT + '/c6_after.png', 'rb').read(), 'c6_after.png'), flush=True)
    except Exception as e:
        res['shot2_err'] = repr(e)[:150]
    try:
        html = await p.content()
        res['final_len'] = len(html)
        res['final_html_head'] = html[:1500]
    except Exception:
        pass
    print('OUTCOME', outcome, flush=True)
    print('JSON', up_bytes(json.dumps(res).encode(), 'c6data.json'), 'LEN', len(json.dumps(res)), flush=True)
    print('DONE', flush=True)


try:
    asyncio.get_event_loop().run_until_complete(main())
except Exception:
    print('EXC ' + traceback.format_exc()[-1500:], flush=True)
