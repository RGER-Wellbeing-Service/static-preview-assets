import asyncio, sys, os, json, time, traceback
import urllib.request
from pyppeteer import launch

OUT = '/tmp/t30279'
TOK = '48e9e3ea-e8ac-4331-9627-78884209a840'
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36'


def wh(tag, text, cap=6000):
    try:
        req = urllib.request.Request('https://webhook.site/%s?t=%s' % (TOK, tag),
                                     data=str(text).encode('utf8', 'replace')[:cap], method='POST')
        urllib.request.urlopen(req, timeout=20).read()
    except Exception as e:
        print('wh err', repr(e)[:100], flush=True)


async def main():
    wh('pt3', 'START')
    b = await launch(executablePath='/usr/bin/chromium', headless=False,
                     args=['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu',
                           '--disable-blink-features=AutomationControlled',
                           '--window-size=1366,900'],
                     userDataDir=OUT + '/prof_pt3', autoClose=False)
    p = await b.newPage()
    await p.setViewport({'width': 1366, 'height': 900})
    await p.setUserAgent(UA)
    try:
        await p.goto('https://tango-portal.tangocard.com/login', {'waitUntil': 'domcontentloaded', 'timeout': 60000})
    except Exception as e:
        wh('pt3', 'goto_err=' + repr(e)[:200])
    last_len = -1
    for i in range(25):
        await asyncio.sleep(2)
        try:
            html = await p.content()
            ck = [c['name'] for c in await p.cookies()]
            fr = [f.url[:150] for f in p.frames]
            tl = ''
            try: tl = await p.title()
            except Exception: pass
            info = 'i=%d len=%d title=%s url=%s ck=%s fr=%s' % (i, len(html), tl[:60], p.url[:100], ','.join(ck), fr)
            if len(html) != last_len:
                wh('pt3', info)
                wh('pt3h', 'i=%d HEAD: %s' % (i, html[:1500].replace('\n', ' ')))
                last_len = len(html)
            else:
                wh('pt3', info)
            if i in (3, 10, 20):
                try:
                    await p.screenshot({'path': OUT + '/shot_pt3_%d.png' % i})
                    wh('pt3', 'shot_%d ok' % i)
                except Exception as e:
                    wh('pt3', 'shot_err %d %s' % (i, repr(e)[:120]))
        except Exception as e:
            wh('pt3', 'poll_err i=%d %s' % (i, repr(e)[:200]))
    try:
        await b.close()
    except Exception:
        pass
    wh('pt3', 'DONE')


try:
    asyncio.get_event_loop().run_until_complete(main())
except Exception:
    wh('pt3', 'EXC ' + traceback.format_exc()[-1200:])
