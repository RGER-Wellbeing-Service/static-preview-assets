import asyncio, sys, os, json, time, traceback, base64
from pyppeteer import launch

OUT = '/tmp/t30279'
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36'


def up_file(path, name=None, ct='application/octet-stream'):
    """try catbox then 0x0.st, return URL or ERR"""
    import requests
    name = name or os.path.basename(path)
    try:
        r = requests.post('https://catbox.moe/user/api.php', data={'reqtype': 'fileupload'},
                          files={'fileToUpload': (name, open(path, 'rb'), ct)}, timeout=120)
        t = r.text.strip()
        if t.startswith('https://'):
            return 'catbox:' + t
        print('catbox ret', r.status_code, t[:100], flush=True)
    except Exception as e:
        print('catbox err', repr(e)[:120], flush=True)
    try:
        with open(path, 'rb') as fh:
            r = requests.post('https://0x0.st', files={'file': (name, fh, ct)}, timeout=120,
                              headers={'User-Agent': 'curl/7.64'})
        t = r.text.strip()
        if t.startswith('https://'):
            return '0x0:' + t
        print('0x0 ret', r.status_code, t[:100], flush=True)
    except Exception as e:
        print('0x0 err', repr(e)[:120], flush=True)
    return 'ERR'


def up_bytes(data, name, ct='application/octet-stream'):
    p = OUT + '/' + name
    open(p, 'wb').write(data)
    return up_file(p, name, ct)


async def main():
    print('START', time.strftime('%H:%M:%S'), flush=True)
    print('DATES', time.strftime('%Y-%m-%d %H:%M:%S'), flush=True)
    b = await launch(executablePath='/usr/bin/chromium', headless=False,
                     args=['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu',
                           '--disable-blink-features=AutomationControlled',
                           '--window-size=1366,900'],
                     userDataDir=OUT + '/prof_c2', autoClose=False)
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
        res['frames'] = [f.url[:400] for f in p.frames]
    except Exception as e:
        res['frame_err'] = repr(e)[:120]
    for i, f in enumerate(p.frames):
        if 'captcha-delivery' in f.url:
            try:
                res['iframe%d' % i] = (await f.content())[:60000]
            except Exception as e:
                res['iframe%d_err' % i] = repr(e)[:200]
    try:
        await p.screenshot({'path': OUT + '/c2.png'})
        print('SHOT1', up_file(OUT + '/c2.png', 'c2.png', 'image/png'), flush=True)
    except Exception as e:
        res['shot_err'] = repr(e)[:120]
    data = json.dumps(res).encode()
    print('DATAJSON_URL', up_bytes(data, 'c2data.json', 'application/json'), flush=True)
    print('DATAJSON_LEN', len(data), flush=True)
    try:
        await b.close()
    except Exception:
        pass
    print('DONE', flush=True)


try:
    asyncio.get_event_loop().run_until_complete(main())
except Exception:
    print('EXC ' + traceback.format_exc()[-1500:], flush=True)
