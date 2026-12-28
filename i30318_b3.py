import asyncio, json
from pyppeteer import launch

async def main():
    browser = await launch(executablePath='/usr/bin/chromium', headless=False,
        args=['--no-sandbox','--disable-dev-shm-usage','--disable-blink-features=AutomationControlled','--window-size=1366,900'])
    page = await browser.newPage()
    await page.setViewport({'width':1366,'height':900})
    await page.goto('https://stores.xoxoday.com/login', {'waitUntil':'networkidle2','timeout':60000})
    await asyncio.sleep(3)
    js = '''async (u,b,h) => {
        const r = await fetch(u, {method:'POST', credentials:'include', headers:Object.assign({'Content-Type':'application/json','pltfm':'4','lng':'en'}, h||{}), body: JSON.stringify(b)});
        const t = await r.text();
        return {status:r.status, len:t.length, body:t.slice(0,900)};
    }'''
    init = await page.evaluate(js, '/chef/api/public/session/init', {'aud':'admin'}, {})
    print('INIT', json.dumps(init))
    tok = ''
    try: tok = json.loads(init['body'])['token']
    except Exception as e: print('tok err', e)
    print('TOK', tok[:80])
    H = {'x-plum-csrf': tok}
    # 1) validate email
    body = {'query':'diy.mutation.validate_email_plum_diy_v2','tag':'diy','variables':{'email':'qa.probe@example.com','token':'','firstname':'Probe','checkDomain':True,'country':'India'}}
    r = await page.evaluate(js, '/chef/api/public/graph/diy/validate_email_plum_diy_v2', body, H)
    print('VALIDATE_EMAIL', json.dumps(r))
    # 2) try without checkDomain
    body2 = {'query':'diy.mutation.validate_email_plum_diy_v2','tag':'diy','variables':{'email':'qa.probe@example.com','token':'','firstname':'Probe','checkDomain':False,'country':'India'}}
    r2 = await page.evaluate(js, '/chef/api/public/graph/diy/validate_email_plum_diy_v2', body2, H)
    print('VALIDATE_EMAIL2', json.dumps(r2))
    # 3) try get_activation_steps
    r3 = await page.evaluate(js, '/chef/api/public/graph/diy/get_activation_steps', {'query':'diy.query.get_activation_steps','tag':'diy','variables':{}}, H)
    print('ACT_STEPS', json.dumps(r3))
    await browser.close()

asyncio.run(main())
