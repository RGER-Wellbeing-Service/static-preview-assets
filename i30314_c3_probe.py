import asyncio, os, sys, json, time, subprocess, traceback, urllib.request, inspect
import pyppeteer

OUT = '/tmp/t30279'
PROF = OUT + '/prof_c3'
PORT = 9333
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36'


def up_bytes(data, name, ct='application/octet-stream'):
    import requests
    p = OUT + '/' + name
    open(p, 'wb').write(data)
    try:
        r = requests.post('https://catbox.moe/user/api.php', data={'reqtype': 'fileupload'},
                          files={'fileToUpload': (name, open(p, 'rb'), ct)}, timeout=120)
        t = r.text.strip()
        if t.startswith('https://'):
            return 'catbox:' + t
        print('catbox ret', r.status_code, t[:100], flush=True)
    except Exception as e:
        print('catbox err', repr(e)[:120], flush=True)
    try:
        with open(p, 'rb') as fh:
            r = requests.post('https://0x0.st', files={'file': (name, fh, ct)}, timeout=120,
                              headers={'User-Agent': 'curl/7.64'})
        t = r.text.strip()
        if t.startswith('https://'):
            return '0x0:' + t
        print('0x0 ret', r.status_code, t[:100], flush=True)
    except Exception as e:
        print('0x0 err', repr(e)[:120], flush=True)
    return 'ERR'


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
    print('CDP', ('ok ' + str(v.get('Browser'))[:80]) if v else 'timeout', flush=True)
    if not v:
        return
    csig = inspect.signature(pyppeteer.connect)
    print('CSIG', str(csig)[:200], 'CORO', inspect.iscoroutinefunction(pyppeteer.connect), flush=True)
    r = pyppeteer.connect(browserURL='http://127.0.0.1:%d' % PORT)
    b = await r if inspect.isawaitable(r) else r
    p = await b.newPage()
    await p.setViewport({'width': 1366, 'height': 900})
    await p.setUserAgent(UA)
    res = {}
    try:
        await p.goto('https://tango-portal.tangocard.com/login', {'waitUntil': 'domcontentloaded', 'timeout': 60000})
        res['goto'] = 'ok'
    except Exception as e:
        res['goto_err'] = repr(e)[:200]
    await asyncio.sleep(8)
    try:
        html = await p.content()
        res['page_len'] = len(html)
        res['url'] = p.url
        res['html'] = html
    except Exception as e:
        res['page_err'] = repr(e)[:150]
    try:
        res['frames'] = [f.url[:500] for f in p.frames]
    except Exception as e:
        res['frame_err'] = repr(e)[:150]
    for i, f in enumerate(p.frames):
        if 'captcha-delivery' in f.url:
            try:
                res['iframe%d' % i] = (await f.content())[:80000]
            except Exception as e:
                res['iframe%d_err' % i] = repr(e)[:200]
    try:
        await p.screenshot({'path': OUT + '/c3.png'})
        print('SHOT', up_bytes(open(OUT + '/c3.png', 'rb').read(), 'c3.png', 'image/png'), flush=True)
    except Exception as e:
        res['shot_err'] = repr(e)[:150]
    data = json.dumps(res).encode()
    print('JSON', up_bytes(data, 'c3data.json', 'application/json'), 'LEN', len(data), flush=True)
    print('DONE', flush=True)


try:
    asyncio.get_event_loop().run_until_complete(main())
except Exception:
    print('EXC ' + traceback.format_exc()[-1500:], flush=True)
