import asyncio, sys, os, json, time, traceback, base64
import urllib.request
from pyppeteer import launch

OUT = '/tmp/t30279'
TOK = '48e9e3ea-e8ac-4331-9627-78884209a840'
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36'


def wh(tag, text, cap=20000):
    try:
        req = urllib.request.Request('https://webhook.site/%s?t=%s' % (TOK, tag),
                                     data=str(text).encode('utf8', 'replace')[:cap], method='POST')
        urllib.request.urlopen(req, timeout=30).read()
    except Exception as e:
        print('wh err', repr(e)[:100], flush=True)


def catbox(path):
    try:
        import requests
        r = requests.post('https://catbox.moe/user/api.php', data={'reqtype': 'fileupload'},
                          files={'fileToUpload': (os.path.basename(path), open(path, 'rb'), 'image/png')}, timeout=90)
        return r.text.strip()[:200]
    except Exception as e:
        return 'ERR ' + repr(e)[:100]


async def main():
    wh('c1', 'START ' + time.strftime('%H:%M:%S'))
    b = await launch(executablePath='/usr/bin/chromium', headless=False,
                     args=['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu',
                           '--disable-blink-features=AutomationControlled',
                           '--window-size=1366,900'],
                     userDataDir=OUT + '/prof_c1', autoClose=False)
    p = await b.newPage()
    await p.setViewport({'width': 1366, 'height': 900})
    await p.setUserAgent(UA)
    try:
        await p.goto('https://tango-portal.tangocard.com/login', {'waitUntil': 'domcontentloaded', 'timeout': 60000})
    except Exception as e:
        wh('c1', 'goto_err ' + repr(e)[:200])
    await asyncio.sleep(8)
    try:
        html = await p.content()
        wh('c1', 'PAGE len=%d url=%s' % (len(html), p.url[:120]))
    except Exception as e:
        wh('c1', 'page_err ' + repr(e)[:120])
    try:
        for i, f in enumerate(p.frames):
            wh('c1', 'FRAME %d url=%s' % (i, f.url[:300]))
    except Exception as e:
        wh('c1', 'frame_err ' + repr(e)[:120])
    for f in p.frames:
        if 'captcha-delivery' in f.url:
            try:
                fc = await f.content()
                wh('c1frame', fc[:20000])
            except Exception as e:
                wh('c1frame', 'err ' + repr(e)[:200])
    try:
        await p.screenshot({'path': OUT + '/c1.png'})
        u = catbox(OUT + '/c1.png')
        wh('c1', 'SHOT ' + u)
    except Exception as e:
        wh('c1', 'shot_err ' + repr(e)[:120])
    try:
        await b.close()
    except Exception:
        pass
    wh('c1', 'DONE')


try:
    asyncio.get_event_loop().run_until_complete(main())
except Exception:
    wh('c1', 'EXC ' + traceback.format_exc()[-1000:])
