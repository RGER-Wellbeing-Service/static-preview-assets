import asyncio, json
from pyppeteer import launch

async def main():
    browser = await launch(executablePath='/usr/bin/chromium', headless=False,
        args=['--no-sandbox','--disable-dev-shm-usage','--disable-blink-features=AutomationControlled','--window-size=1366,900'])
    page = await browser.newPage()
    await page.setViewport({'width':1366,'height':900})
    await page.goto('https://stores.xoxoday.com/admin/signup', {'waitUntil':'networkidle2','timeout':60000})
    await asyncio.sleep(4)
    print('URL', page.url)
    print('TITLE', await page.title())
    txt = await page.evaluate('document.body.innerText.slice(0,1200)')
    print('BODY', txt.replace('\n',' | ')[:900])
    res = await page.evaluate('''async () => {
        const r = await fetch('/chef/api/public/graph/diy/validate_email_plum_diy_v2', {method:'POST', headers:{'Content-Type':'application/json','pltfm':'4','lng':'en'}, body: JSON.stringify({query:'diy.mutation.validate_email_plum_diy_v2',tag:'diy',variables:{email:'qa.probe@example.com',token:'',firstname:'Probe',checkDomain:true,country:'India'}})});
        const t = await r.text();
        return {status:r.status, len:t.length, body:t.slice(0,900)};
    }''')
    print('FETCH', json.dumps(res))
    await browser.close()

asyncio.run(main())
