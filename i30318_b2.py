import asyncio, json
from pyppeteer import launch

async def main():
    browser = await launch(executablePath='/usr/bin/chromium', headless=False,
        args=['--no-sandbox','--disable-dev-shm-usage','--disable-blink-features=AutomationControlled','--window-size=1366,900'])
    page = await browser.newPage()
    await page.setViewport({'width':1366,'height':900})
    await page.goto('https://stores.xoxoday.com/login', {'waitUntil':'networkidle2','timeout':60000})
    await asyncio.sleep(3)
    print('URL', page.url)
    print('UA', await page.evaluate('navigator.userAgent'))
    print('INNERW', await page.evaluate('window.innerWidth'))
    cookies = await page.cookies()
    print('COOKIES', json.dumps([{ 'name':c['name'],'domain':c['domain'],'len':len(c['value'])} for c in cookies]))
    txt = await page.evaluate('document.body.innerText.slice(0,600)')
    print('BODY', txt.replace('\n',' | ')[:600])
    for name, url, body in [
      ('session_init','/chef/api/public/session/init', {'aud':'admin'}),
      ('validate_email','/chef/api/public/graph/diy/validate_email_plum_diy_v2', {'query':'diy.mutation.validate_email_plum_diy_v2','tag':'diy','variables':{'email':'qa.probe@example.com','token':'','firstname':'Probe','checkDomain':True,'country':'India'}}),
    ]:
        js = '''async (u,b) => {
            const r = await fetch(u, {method:'POST', credentials:'include', headers:{'Content-Type':'application/json','pltfm':'4','lng':'en'}, body: JSON.stringify(b)});
            const t = await r.text();
            return {status:r.status, len:t.length, body:t.slice(0,700)};
        }'''
        res = await page.evaluate(js, url, body)
        print('FETCH_'+name, json.dumps(res))
    cookies2 = await page.cookies()
    print('COOKIES2', json.dumps([{ 'name':c['name'],'domain':c['domain'],'len':len(c['value'])} for c in cookies2]))
    await browser.close()

asyncio.run(main())
