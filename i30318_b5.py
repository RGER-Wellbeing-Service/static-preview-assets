import asyncio, json
from pyppeteer import launch

async def main():
    browser = await launch(executablePath='/usr/bin/chromium', headless=False,
        args=['--no-sandbox','--disable-dev-shm-usage','--disable-blink-features=AutomationControlled','--window-size=1366,900'])
    page = await browser.newPage()
    await page.setViewport({'width':1366,'height':900})
    logs=[]
    page.on('response', lambda r: logs.append((r.status, r.url)))
    try:
        resp = await page.goto('https://accounts.xoxoday.com/signup?client_id=1', {'waitUntil':'networkidle2','timeout':60000})
        print('GOTO', resp.status if resp else None)
    except Exception as e:
        print('GOTO ERR', repr(e)[:200])
    await asyncio.sleep(5)
    print('URL', page.url)
    print('TITLE', await page.title())
    txt = await page.evaluate('document.body.innerText.slice(0,800)')
    print('BODY', txt.replace('\n',' | ')[:800])
    print('CONFIG', await page.evaluate('''(() => { try { return JSON.stringify(config); } catch(e) { return 'noconfig:'+e; } })()'''))
    print('COOKIES', json.dumps([{'n':c['name'],'d':c['domain'],'l':len(c['value'])} for c in await page.cookies()]))
    print('NETLOG', json.dumps(logs[-40:]))
    await browser.close()

asyncio.run(main())
