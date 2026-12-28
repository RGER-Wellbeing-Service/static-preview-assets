import asyncio, sys, os, json, time
from pyppeteer import launch

OUT = '/tmp/t30279'
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36'


async def main():
    b = await launch(executablePath='/usr/bin/chromium', headless=False,
                     args=['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu',
                           '--disable-blink-features=AutomationControlled',
                           '--window-size=1366,900'],
                     userDataDir=OUT + '/prof_main',
                     autoClose=False)
    p = await b.newPage()
    await p.setViewport({'width': 1366, 'height': 900})
    await p.setUserAgent(UA)
    await p.goto('https://example.com', {'waitUntil': 'domcontentloaded', 'timeout': 30000})
    print('EX_TITLE', await p.title(), flush=True)
    try:
        await p.goto('https://tango-portal.tangocard.com/login', {'waitUntil': 'domcontentloaded', 'timeout': 60000})
    except Exception as e:
        print('goto err', repr(e)[:150], flush=True)
    t0 = time.time()
    state = 'unknown'
    for i in range(50):
        await asyncio.sleep(1)
        try:
            html = await p.content()
            cookies = await p.cookies()
            ck = [c['name'] for c in cookies]
            frames = [f.url for f in p.frames]
            if i % 5 == 0 or i < 3:
                print('i', i, 'len', len(html), 'ck', ck, 'url', p.url[:90], flush=True)
            if 'captcha-delivery' in ' '.join(frames).lower():
                print('CAPTCHA FRAME', [u[:120] for u in frames], flush=True)
            blocked = ('temporarily restricted' in html.lower()) or ('a robot on the same network' in html.lower())
            if 'datadome' in ck and len(html) > 2500 and 'captcha-delivery' not in html.lower() and not blocked:
                state = 'CLEAN'
                break
            if blocked:
                state = 'BLOCKED'
                break
        except Exception as e:
            print('poll err', repr(e)[:120], flush=True)
    print('STATE', state, 'elapsed', round(time.time() - t0, 1), flush=True)
    try:
        html = await p.content()
        open(OUT + '/tango_login.html', 'w').write(html)
        print('FINAL_URL', p.url[:200], flush=True)
        print('TITLE', await p.title(), flush=True)
        print('HTML_HEAD', html[:400].replace('\n', ' '), flush=True)
        cookies = await p.cookies()
        print('COOKIES', [(c['name'], c['domain']) for c in cookies], flush=True)
        await p.screenshot({'path': OUT + '/tango_login.png'})
        frames = [f.url for f in p.frames]
        print('FRAMES', [u[:150] for u in frames], flush=True)
    except Exception as e:
        print('dump err', repr(e)[:150], flush=True)
    await b.close()
    print('PTEST_DONE', flush=True)

asyncio.get_event_loop().run_until_complete(main())
