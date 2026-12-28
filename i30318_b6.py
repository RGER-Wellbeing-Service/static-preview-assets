import asyncio, json
from pyppeteer import launch

async def main():
    browser = await launch(executablePath='/usr/bin/chromium', headless=False,
        args=['--no-sandbox','--disable-dev-shm-usage','--disable-blink-features=AutomationControlled','--window-size=1366,900'])
    page = await browser.newPage()
    await page.setViewport({'width':1366,'height':900})
    await page.goto('https://stores.xoxoday.com/login', {'waitUntil':'networkidle2','timeout':60000})
    await asyncio.sleep(2)
    js = '''async (u,b,h) => {
        const r = await fetch(u, {method:'POST', credentials:'include', headers:Object.assign({'Content-Type':'application/json','lng':'en'}, h||{}), body: JSON.stringify(b)});
        const t = await r.text();
        return {status:r.status, len:t.length, body:t.slice(0,500)};
    }'''
    init = await page.evaluate(js, '/chef/api/public/session/init', {'aud':'admin'}, {'pltfm':'4'})
    print('INIT', json.dumps(init))
    tok=''
    try: tok = json.loads(init['body'])['token']
    except: pass
    print('TOK', tok)
    body = {'query':'diy.query.diy_client_config','tag':'diy','variables':{'client_id':'1'}}
    url='/chef/api/public/graph/diy/diy_client_config'
    variants = [
      ('p0_csrf', {'pltfm':'0','csrf':tok}),
      ('p0_xcsrf', {'pltfm':'0','x-plum-csrf':tok}),
      ('p4_csrf', {'pltfm':'4','csrf':tok}),
      ('p4_xcsrf', {'pltfm':'4','x-plum-csrf':tok}),
      ('p0_none', {'pltfm':'0'}),
      ('p4_none', {'pltfm':'4'}),
    ]
    for tag,h in variants:
        r = await page.evaluate(js, url, body, h)
        print(tag, json.dumps(r))
    # also no-suffix graph url
    for u2 in ['/chef/api/public/graph', '/chef/api/public/graph/diy']:
        r = await page.evaluate(js, u2, body, {'pltfm':'0','csrf':tok})
        print('URL '+u2, json.dumps(r))
    await browser.close()

asyncio.run(main())
