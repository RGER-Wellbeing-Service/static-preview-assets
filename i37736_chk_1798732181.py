import asyncio, subprocess, os, sys, time, traceback

def sh(c):
    try:
        return subprocess.check_output(c, shell=True, stderr=subprocess.STDOUT, timeout=20).decode('utf8', 'replace').strip()[:300]
    except Exception as e:
        return 'ERR:%r' % (e,)

print('D0|chrome=', sh('ls -l /usr/bin/chromium 2>&1; /usr/bin/chromium --version 2>&1'))
print('D1|xvfb=', sh('command -v Xvfb; ls /usr/bin/Xvfb 2>&1'))
print('D2|py=', sh('python3 -c "import pyppeteer,sys;print(pyppeteer.__version__)" 2>&1; python3 -c "import playwright;print(\'pw ok\')" 2>&1'))
print('D3|proc=', sh('pgrep -af chromium | head -3; ls -d /tmp/t30279 2>&1'))

UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36'
URLS = sys.argv[1].split(',') if len(sys.argv) > 1 else ['https://example.com/', 'https://api.github.com/']

async def main():
    from pyppeteer import launch
    t0 = time.time()
    b = await launch(executablePath='/usr/bin/chromium', headless=True,
                     args=['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu',
                           '--ignore-certificate-errors', '--disable-web-security',
                           '--no-first-run', '--disable-extensions'],
                     autoClose=False)
    print('BUP|%.1fs|%s' % (time.time() - t0, b.version if hasattr(b, 'version') else '?'), flush=True)
    p = await b.newPage()
    for u in URLS:
        t = time.time()
        try:
            r = await p.goto(u, {'timeout': 12000, 'waitUntil': 'domcontentloaded'})
            st = r.status if r else -1
            try:
                tl = await p.title()
            except Exception:
                tl = ''
            try:
                body = await p.evaluate('document.body ? document.body.innerText.slice(0,120) : ""')
            except Exception:
                body = ''
            print('B|%s|%d|%.1fs|%s|%s' % (u, st, time.time() - t, (tl or '')[:60].replace('\n', ' '), (body or '')[:120].replace('\n', ' ')), flush=True)
        except Exception as e:
            print('B|%s|ERR|%.1fs|%s' % (u, time.time() - t, repr(e)[:200].replace('\n', ' ')), flush=True)
    try:
        await b.close()
    except Exception:
        pass
    print('DONE|%.1fs' % (time.time() - t0))

try:
    asyncio.get_event_loop().run_until_complete(main())
except Exception:
    print('EXC|' + traceback.format_exc()[-800:].replace('\n', ' '))