import asyncio, sys, os, json, time, traceback
import urllib.request
from pyppeteer import launch

OUT = '/tmp/t30279'
TOK = '48e9e3ea-e8ac-4331-9627-78884209a840'
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36'


def wh(tag, text):
    try:
        req = urllib.request.Request('https://webhook.site/%s?t=%s' % (TOK, tag),
                                     data=str(text).encode('utf8', 'replace')[:4000], method='POST')
        urllib.request.urlopen(req, timeout=20).read()
    except Exception as e:
        print('wh err', repr(e)[:100], flush=True)


async def main():
    wh('pt2', 'START ' + time.strftime('%H:%M:%S'))
    b = await launch(executablePath='/usr/bin/chromium', headless=False,
                     args=['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu',
                           '--disable-blink-features=AutomationControlled',
                           '--window-size=1366,900'],
                     userDataDir=OUT + '/prof_pt2', autoClose=False)
    p = await b.newPage()
    await p.setViewport({'width': 1366, 'height': 900})
    await p.setUserAgent(UA)
    await p.goto('https://example.com', {'waitUntil': 'domcontentloaded', 'timeout': 30000})
    wh('pt2', 'EX_TITLE=' + (await p.title()))
    try:
        await p.goto('https://tango-portal.tangocard.com/login', {'waitUntil': 'domcontentloaded', 'timeout': 60000})
    except Exception as e:
        wh('pt2', 'goto_err=' + repr(e)[:150])
    state = 'unknown'
    for i in range(40):
        await asyncio.sleep(1)
        try:
            html = await p.content()
            ck = [c['name'] for c in await p.cookies()]
            if i % 8 == 0:
                wh('pt2', 'i=%d len=%d ck=%s url=%s' % (i, len(html), ','.join(ck), p.url[:80]))
            frames = ' '.join([f.url for f in p.frames]).lower()
            blocked = ('temporarily restricted' in html.lower()) or ('a robot on the same network' in html.lower())
            if 'datadome' in ck and len(html) > 2500 and 'captcha-delivery' not in html.lower() and not blocked:
                state = 'CLEAN'
                break
            if blocked:
                state = 'BLOCKED'
                break
        except Exception as e:
            wh('pt2', 'poll_err=' + repr(e)[:100])
    html = await p.content()
    open(OUT + '/tango_login.html', 'w').write(html)
    await p.screenshot({'path': OUT + '/tango_login.png'})
    frames = [f.url[:120] for f in p.frames]
    wh('pt2', 'STATE=%s elapsed_url=%s title=%s len=%d ck=%s frames=%s head=%s' % (
        state, p.url[:100], (await p.title())[:80], len(html),
        ','.join([c['name'] for c in await p.cookies()]), frames[:5], html[:200].replace('\n', ' ')))
    await b.close()
    wh('pt2', 'DONE')


try:
    asyncio.get_event_loop().run_until_complete(main())
except Exception:
    wh('pt2', 'EXC ' + traceback.format_exc()[-1000:])
