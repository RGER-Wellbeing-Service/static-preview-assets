import asyncio, os, sys, json, time, subprocess, traceback, urllib.request, inspect
import pyppeteer

OUT = '/tmp/t30279'
PROF = OUT + '/prof_c8'
PORT = 9337
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36'
STEALTH = """
Object.defineProperty(navigator,'webdriver',{get:()=>undefined});
Object.defineProperty(navigator,'languages',{get:()=>['en-US','en']});
window.chrome = window.chrome || {runtime:{}};
"""


def targets():
    try:
        with urllib.request.urlopen('http://127.0.0.1:%d/json/list' % PORT, timeout=5) as f:
            d = json.loads(f.read().decode())
        return [(t.get('type'), (t.get('url') or '')[:70]) for t in d]
    except Exception as e:
        return 'ERR ' + repr(e)[:80]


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
    logf = open(OUT + '/c8_chrome.log', 'wb')
    subprocess.Popen(['/usr/lib/chromium/chromium', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu',
                      '--disable-blink-features=AutomationControlled', '--window-size=1366,900',
                      '--user-data-dir=' + PROF, '--remote-debugging-port=%d' % PORT, 'about:blank'],
                     stdout=logf, stderr=logf, preexec_fn=os.setsid)
    v = wait_cdp(150)
    print('CDP', 'ok' if v else 'timeout', 'targets', targets(), flush=True)
    if not v:
        return
    r = pyppeteer.connect(browserURL='http://127.0.0.1:%d' % PORT)
    b = await r if inspect.isawaitable(r) else r
    p = await b.newPage()
    await p.setViewport({'width': 1366, 'height': 900})
    await p.setUserAgent(UA)
    await p.evaluateOnNewDocument(STEALTH)
    print('after newPage targets', targets(), flush=True)
    try:
        await p.goto('https://tango-portal.tangocard.com/login', {'waitUntil': 'domcontentloaded', 'timeout': 60000})
        print('GOTO ok', flush=True)
    except Exception as e:
        print('goto_err', repr(e)[:200], flush=True)
    for k in (1, 2, 4, 6):
        await asyncio.sleep(2 if k > 1 else 1)
        try:
            ln = await p.evaluate('document.documentElement.outerHTML.length')
        except Exception as e:
            ln = 'ERR ' + repr(e)[:120]
        print('t=%ds targets=%s len=%s' % (k * 2, targets(), ln), flush=True)
    try:
        await p.screenshot({'path': OUT + '/c8_0.png'})
        r = subprocess.run(['curl', '-sS', '-m', '120', '-F', 'file=@' + OUT + '/c8_0.png',
                            'https://tmpfiles.org/api/v1/upload'], stdout=subprocess.PIPE, timeout=150)
        print('SHOT', r.stdout.decode('utf8', 'replace').strip()[:200], flush=True)
    except Exception as e:
        print('shot_err', repr(e)[:120], flush=True)
    try:
        logf.flush()
        d = open(OUT + '/c8_chrome.log', 'rb').read()[-800:]
        print('CHROME_LOG', d.decode('utf8', 'replace').replace('\n', ' ')[:800], flush=True)
    except Exception as e:
        print('logerr', repr(e)[:80])
    print('DONE', flush=True)


try:
    asyncio.get_event_loop().run_until_complete(main())
except Exception:
    print('EXC ' + traceback.format_exc()[-1200:], flush=True)
