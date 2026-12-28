import asyncio, json
from pyppeteer import launch

async def main():
    browser = await launch(executablePath='/usr/bin/chromium', headless=False,
        args=['--no-sandbox','--disable-dev-shm-usage','--disable-blink-features=AutomationControlled','--window-size=1366,900'])
    page = await browser.newPage()
    await page.setViewport({'width':1366,'height':900})
    await page.goto('https://accounts.xoxoday.com/login', {'waitUntil':'networkidle2','timeout':60000})
    await asyncio.sleep(3)
    print('URL', page.url)
    print('TITLE', await page.title())
    ck = await page.cookies()
    print('COOKIES', json.dumps([{'n':c['name'],'d':c['domain'],'l':len(c['value'])} for c in ck]))
    print('BODY', (await page.evaluate('document.body.innerText.slice(0,400)')).replace('\n',' | ')[:400])
    print('AUTHURL', await page.evaluate('(typeof config!=="undefined")?JSON.stringify(config):"noconfig"'))
    js = '''async (u,b,h) => {
        const r = await fetch(u, {method:'POST', credentials:'include', headers:Object.assign({'Content-Type':'application/json','pltfm':'0','lng':'en'}, h||{}), body: JSON.stringify(b)});
        const t = await r.text();
        return {status:r.status, len:t.length, body:t.slice(0,600)};
    }'''
    # diy_client_config
    r = await page.evaluate(js, '/chef/api/public/graph/diy/diy_client_config', {'query':'diy.query.diy_client_config','tag':'diy','variables':{'client_id':'1'}}, {})
    print('CLIENT_CONFIG', json.dumps(r))
    # csrf header empty
    r2 = await page.evaluate(js, '/chef/api/public/graph/diy/diy_client_config', {'query':'diy.query.diy_client_config','tag':'diy','variables':{'client_id':'1'}}, {'csrf':''})
    print('CLIENT_CONFIG_CSRF', json.dumps(r2))
    # session init
    r3 = await page.evaluate(js, '/chef/api/public/session/init', {'aud':'admin'}, {'pltfm':'4'})
    print('INIT', json.dumps(r3))
    await browser.close()

asyncio.run(main())
