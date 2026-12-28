import asyncio, os, sys, json, time, subprocess, traceback, urllib.request, inspect, random
import pyppeteer

OUT = '/tmp/t30279'
PROF = OUT + '/prof_c7a'
PORT = 9335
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
    html = await p.content()
    print('MAINLEN', len(html), flush=True)
    res['main_len'] = len(html)
    try:
        ft = await cdp.send('Page.getFrameTree')
        res['frametree'] = json.dumps(ft)[:3000]
        print('FT', json.dumps(ft)[:3000], flush=True)
        # collect child frames
        cf = []
        node = ft.get('frameTree', {})
        for ch in node.get('childFrames', []) or []:
            cf.append(ch.get('frame', {}).get('id'))
            for ch2 in ch.get('childFrames', []) or []:
                cf.append(ch2.get('frame', {}).get('id'))
        res['child_frames'] = cf
        for i, fid in enumerate(cf):
            try:
                w = await cdp.send('Page.createIsolatedWorld', {'frameId': fid, 'worldName': 'iso%d' % i,
                                                                'grantUniveralAccess': True})
                ctx = w.get('executionContextId')
                ev = await cdp.send('Runtime.evaluate', {
                    'contextId': ctx, 'returnByValue': True,
                    'expression': "(document.body?document.body.innerText:'').slice(0,600)"})
                res['frame%d_text' % i] = ev.get('result', {}).get('value')
                ev2 = await cdp.send('Runtime.evaluate', {
                    'contextId': ctx, 'returnByValue': True,
                    'expression': """(() => {
                        const out=[]; const all=document.querySelectorAll('*');
                        for (const el of all) {
                            const r=el.getBoundingClientRect();
                            if (r.width>=15 && r.height>=15 && r.top<900 && r.left<1366) {
                                out.push([el.tagName, (el.id||''), (el.className||'').toString().slice(0,30),
                                          Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height),
                                          (el.getAttribute('role')||''), (el.type||''), (el.getAttribute('aria-label')||'').slice(0,30)]);
                            }
                        }
                        return JSON.stringify(out.slice(0,120));
                    })()"""})
                res['frame%d_els' % i] = ev2.get('result', {}).get('value')
            except Exception as e:
                res['frame%d_err' % i] = repr(e)[:200]
    except Exception as e:
        res['ft_err'] = repr(e)[:200]
    try:
        await p.screenshot({'path': OUT + '/c7a_0.png'})
        print('SHOT0', up_bytes(open(OUT + '/c7a_0.png', 'rb').read(), 'c7a_0.png'), flush=True)
    except Exception as e:
        res['shot_err'] = repr(e)[:150]
    print('TEXT1', (res.get('frame0_text') or '')[:400].replace('\n', ' | '), flush=True)
    print('ELS1', (res.get('frame0_els') or '')[:1500], flush=True)
    print('OUTCOME mainlen', res['main_len'], flush=True)
    js = json.dumps(res)
    open(OUT + '/c7adata.json', 'w').write(js)
    print('JSONLEN', len(js), flush=True)
    print('DONE', flush=True)


try:
    asyncio.get_event_loop().run_until_complete(main())
except Exception:
    print('EXC ' + traceback.format_exc()[-1500:], flush=True)
