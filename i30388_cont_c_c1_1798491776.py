import asyncio, os, sys, json, time, base64, re, subprocess, traceback, urllib.request
import websockets

OUT = '/tmp/t30279'
PROXY_PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 18800
TAG = sys.argv[2] if len(sys.argv) > 2 else 'c'
PROF = OUT + '/prof_z' + TAG
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36'
STEALTH = "Object.defineProperty(navigator,'webdriver',{get:()=>undefined});Object.defineProperty(navigator,'languages',{get:()=>['en-US','en']});window.chrome=window.chrome||{runtime:{}};"
LOG = OUT + '/a_chrome_' + TAG + '.log'

EVENTS = []
PENDING = {}
ID = [0]
WS = [None]
CDP_PORT = [0]
T0 = time.time()


def sh(c, t=20):
    try:
        return subprocess.run(c, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=t).stdout.decode('utf8', 'replace')
    except Exception as e:
        return 'ERR ' + repr(e)


def kill_chrome():
    killed = []
    for pid in os.listdir('/proc'):
        if not pid.isdigit():
            continue
        try:
            comm = open('/proc/%s/comm' % pid).read().strip()
        except Exception:
            continue
        if comm in ('chromium', 'chrome', 'chrome_crashpad', 'chromium-browse'):
            try:
                os.kill(int(pid), 9)
                killed.append(pid + ':' + comm)
            except Exception:
                pass
    return killed


def up_bytes(data, name):
    p = OUT + '/' + name
    open(p, 'wb').write(data)
    r = subprocess.run(['curl', '-sS', '-m', '100', '-F', 'file=@' + p, 'https://tmpfiles.org/api/v1/upload'],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=130)
    t = r.stdout.decode('utf8', 'replace').strip()
    try:
        j = json.loads(t)
        return 'tmp:' + j['data']['url'].replace('tmpfiles.org/', 'tmpfiles.org/dl/')
    except Exception:
        return 'ERR ' + t[:120]


async def reader(ws):
    try:
        async for msg in ws:
            try:
                d = json.loads(msg)
            except Exception:
                continue
            if 'id' in d:
                f = PENDING.pop(d['id'], None)
                if f is not None and not f.done():
                    f.set_result(d)
            else:
                EVENTS.append(d)
    except Exception as e:
        EVENTS.append({'method': '_WS_CLOSED', 'params': repr(e)[:80]})
        print('READER_END', repr(e)[:100], flush=True)


def page_ws_url(port):
    try:
        with urllib.request.urlopen('http://127.0.0.1:%d/json/list' % port, timeout=5) as f:
            d = json.loads(f.read().decode())
        for t in d:
            if t.get('type') == 'page':
                return t.get('webSocketDebuggerUrl')
    except Exception:
        return None
    return None


async def call(method, params=None, timeout=40):
    ID[0] += 1
    mid = ID[0]
    f = asyncio.get_event_loop().create_future()
    PENDING[mid] = f
    try:
        await WS[0].send(json.dumps({'id': mid, 'method': method, 'params': params or {}}))
    except Exception as e:
        PENDING.pop(mid, None)
        return {'error': {'message': 'sendfail ' + repr(e)[:90]}}
    try:
        return await asyncio.wait_for(f, timeout)
    except asyncio.TimeoutError:
        PENDING.pop(mid, None)
        return {'error': {'message': 'timeout'}}
    except Exception as e:
        PENDING.pop(mid, None)
        return {'error': {'message': repr(e)[:120]}}


async def ev(expr, ctx=None, timeout=40):
    p = {'expression': expr, 'returnByValue': True, 'awaitPromise': False}
    if ctx:
        p['contextId'] = ctx
    r = await call('Runtime.evaluate', p, timeout)
    try:
        return r['result']['result'].get('value')
    except Exception:
        return 'EVAL_ERR ' + json.dumps(r)[:180]


async def eva(expr, ctx=None, timeout=60):
    p = {'expression': expr, 'returnByValue': True, 'awaitPromise': True}
    if ctx:
        p['contextId'] = ctx
    r = await call('Runtime.evaluate', p, timeout)
    try:
        return r['result']['result'].get('value')
    except Exception:
        return 'EVAL_ERR ' + json.dumps(r)[:180]


def capctxs(since=0):
    out = []
    for e in EVENTS[since:]:
        if e.get('method') == 'Runtime.executionContextCreated':
            c = e['params'].get('context', {})
            org = c.get('origin') or ''
            if 'captcha-delivery' in org:
                out.append((c.get('id'), org, (c.get('auxData', {}) or {}).get('frameId', '')[:8]))
    return out


def netlist(kind='captcha'):
    out = []
    for e in EVENTS:
        if e.get('method') == 'Network.responseReceived':
            p = e['params']
            r = p.get('response', {})
            u = r.get('url', '')
            if kind == 'captcha' and 'captcha-delivery' not in u:
                continue
            out.append((r.get('status'), (r.get('mimeType') or '')[:24], u[:160]))
    return out


def audio_reqs():
    out = []
    for e in EVENTS:
        if e.get('method') == 'Network.responseReceived':
            p = e['params']
            r = p.get('response', {})
            u = r.get('url', '')
            mt = (r.get('mimeType') or '')
            if mt.startswith('audio') or any(x in u.lower() for x in ('.mp3', '.wav', '.ogg', '.m4a', 'audio')):
                out.append((p.get('requestId'), u[:220], mt))
    return out


async def main():
    print('START', time.strftime('%H:%M:%S'), 'tag', TAG, 'proxy', PROXY_PORT, flush=True)
    print('CHROMIUM', sh('/usr/lib/chromium/chromium --version').strip()[:60], flush=True)
    k = kill_chrome()
    print('KILLED', len(k), ','.join(k[:20]), flush=True)
    time.sleep(1.0)
    sh('rm -rf %s; rm -f %s' % (PROF, LOG))
    os.makedirs(PROF, exist_ok=True)
    logf = open(LOG, 'wb')
    subprocess.Popen(['/usr/lib/chromium/chromium', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu',
                      '--disable-blink-features=AutomationControlled',
                      '--disable-features=site-per-process,IsolateOrigins',
                      '--window-size=1366,900',
                      '--proxy-server=http://127.0.0.1:%d' % PROXY_PORT,
                      '--user-data-dir=' + PROF, '--remote-debugging-port=0', 'about:blank'],
                     stdout=logf, stderr=logf, preexec_fn=os.setsid)

    port = None
    waited = 0
    while waited < 120:
        try:
            s = open(LOG, 'rb').read()
        except Exception:
            s = b''
        m = re.search(rb'DevTools listening on ws://127\.0\.0\.1:(\d+)/devtools/browser/([0-9a-f\-]+)', s)
        if m:
            port = int(m.group(1))
            print('PORTLOG', port, 'waited', round(time.time() - T0, 1), flush=True)
            break
        try:
            d = open(PROF + '/DevToolsActivePort').read().split('\n')
            if d and d[0].strip().isdigit():
                port = int(d[0].strip())
                print('PORTFILE', port, 'waited', round(time.time() - T0, 1), flush=True)
                break
        except Exception:
            pass
        await asyncio.sleep(1.0)
        waited += 1
    if not port:
        print('NOPORT waited', waited, flush=True)
        print('LOGTAIL', sh('tail -c 400 %s' % LOG)[:400], flush=True)
        return
    CDP_PORT[0] = port

    u = None
    for i in range(20):
        u = page_ws_url(port)
        if u:
            break
        await asyncio.sleep(1.0)
    print('WSURL', bool(u), 'port', port, flush=True)
    if not u:
        print('NOWS', sh('ls -la %s | tail -5' % OUT)[:200], flush=True)
        return
    WS[0] = await websockets.connect(u, max_size=80 * 1024 * 1024, ping_interval=None)
    asyncio.ensure_future(reader(WS[0]))
    for m, p in (('Page.enable', {}), ('Runtime.enable', {}), ('Network.enable', {}), ('Log.enable', {})):
        await call(m, p)
    await call('Emulation.setUserAgentOverride', {'userAgent': UA})
    await call('Page.addScriptToEvaluateOnNewDocument', {'source': STEALTH})
    await call('Page.navigate', {'url': 'https://tango-portal.tangocard.com/login'})

    state = None
    cid = None
    for i in range(30):
        await asyncio.sleep(2)
        mainlen = await ev('document.documentElement.outerHTML.length')
        cc = capctxs()
        kind = None
        for (c2, org, fid) in cc[-8:]:
            t = await ev("(document.body?document.body.innerText:'').slice(0,260)", c2)
            if isinstance(t, str):
                if 'temporarily restricted' in t or 'hard-block' in t:
                    kind = 'HARD'; cid = c2; break
                if 'Slide right' in t or 'Verification' in t or 'hear 6 digits' in t:
                    kind = 'SLIDER'; cid = c2; break
        print('p%d len=%s ctxs=%d kind=%s' % (i, mainlen, len(cc), kind), flush=True)
        if kind:
            state = kind
            break
        if isinstance(mainlen, int) and mainlen > 3000 and not cc:
            state = 'CLEAN'
            break
    print('STATE', state, 'elapsed', round(time.time() - T0, 1), flush=True)
    if state != 'SLIDER':
        html = await ev('document.documentElement.outerHTML')
        print('MAINLEN', len(html) if isinstance(html, str) else html, flush=True)
        print('URL', (await ev('location.href'))[:150], flush=True)
        if isinstance(html, str):
            print('MAINSNIP', html[:220].replace('\n', ' '), flush=True)
        print('NET', json.dumps(netlist()[-8:])[:700], flush=True)
        print('DONE', flush=True)
        return

    GEOJS = ("(function(){function q(s){var e=document.querySelector(s);if(!e)return null;var r=e.getBoundingClientRect();"
             "return [Math.round(r.left*10)/10,Math.round(r.top*10)/10,Math.round(r.width*10)/10,Math.round(r.height*10)/10];}"
             "return JSON.stringify({u:location.href.slice(0,140),vw:innerWidth,vh:innerHeight,cls:document.body?document.body.className:'',"
             "sl:q('.slider'),tg:q('.sliderTarget'),ct:q('.sliderContainer'),"
             "aud:q('#captcha__audio__button')||q('.captcha__audio__button'),puz:q('#captcha__puzzle__button'),"
             "txt:(document.body?document.body.innerText:'').slice(0,300)});})()")
    geo = None
    for (c2, org, fid) in reversed(capctxs()[-8:]):
        d = await ev(GEOJS, c2)
        print('GEO', c2, str(d)[:300], flush=True)
        if isinstance(d, str) and d.startswith('{'):
            try:
                j = json.loads(d)
                if j.get('sl') or j.get('aud'):
                    geo = j
                    cid = c2
                    break
            except Exception:
                pass
    if geo is None:
        print('NOGEO', flush=True)
        print('DONE', flush=True)
        return
    ifr = await ev("(function(){var f=document.querySelector('iframe');if(!f)return null;var r=f.getBoundingClientRect();return [r.left,r.top,r.width,r.height];})()")
    print('IFRAME_RECT', json.dumps(ifr), flush=True)
    html = await ev('document.documentElement.outerHTML', cid)
    if isinstance(html, str):
        print('FRAME_LEN', len(html), 'DUMP', up_bytes(html.encode(), TAG + '_frame1.html'), flush=True)

    # --- click the audio captcha button (DOM click first, then mouse fallback) ---
    CLIKS = ("(function(){var b=document.querySelector('#captcha__audio__button')||document.querySelector('.captcha__audio__button')||"
             "document.querySelector('[id*=audio]');if(!b)return 'NOBTN';var r=b.getBoundingClientRect();"
             "try{b.click();}catch(e){}return JSON.stringify({id:b.id,cl:(b.className||'').toString().slice(0,40),"
             "x:r.left+r.width/2,y:r.top+r.height/2,w:r.width,h:r.height,txt:(b.innerText||'').slice(0,30)});})()")
    clicked = None
    for (c2, org, fid) in reversed(capctxs()[-8:]):
        v = await ev(CLIKS, c2)
        print('CLIK', c2, str(v)[:200], flush=True)
        if isinstance(v, str) and v.startswith('{'):
            clicked = json.loads(v)
            break
    if clicked is None:
        # maybe button is in the main document
        v = await ev(CLIKS)
        print('CLIK_MAIN', str(v)[:200], flush=True)
        if isinstance(v, str) and v.startswith('{'):
            clicked = json.loads(v)
    await asyncio.sleep(1.0)
    # mouse click fallback (main-frame coords = iframe rect offset + inner coords)
    if clicked and isinstance(ifr, list) and len(ifr) == 4:
        mx = ifr[0] + clicked.get('x', 0)
        my = ifr[1] + clicked.get('y', 0)
        await call('Input.dispatchMouseEvent', {'type': 'mouseMoved', 'x': mx, 'y': my, 'buttons': 0, 'button': 'none'})
        await asyncio.sleep(0.3)
        await call('Input.dispatchMouseEvent', {'type': 'mousePressed', 'x': mx, 'y': my, 'button': 'left', 'buttons': 1, 'clickCount': 1})
        await asyncio.sleep(0.09)
        await call('Input.dispatchMouseEvent', {'type': 'mouseReleased', 'x': mx, 'y': my, 'button': 'left', 'buttons': 0, 'clickCount': 1})
        print('MOUSECLICK', round(mx, 1), round(my, 1), flush=True)
    await asyncio.sleep(3.0)

    INSP = ("JSON.stringify({txt:(document.body?document.body.innerText:'').slice(0,400),"
            "aud:Array.from(document.querySelectorAll('audio,video')).map(function(x){return [x.tagName,(x.src||x.currentSrc||'').slice(0,120),x.duration||0,x.paused];}),"
            "inp:Array.from(document.querySelectorAll('input')).map(function(i){var r=i.getBoundingClientRect();return [i.type||'',i.id||'',i.name||'',(i.className||'').slice(0,24),i.placeholder||'',i.maxLength,Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)];}),"
            "btn:Array.from(document.querySelectorAll('button,[role=button],a')).map(function(b){var r=b.getBoundingClientRect();return [b.id||'',(b.className||'').toString().slice(0,30),(b.innerText||'').slice(0,20).replace(/\\n/g,' '),Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)];}),"
            "els:Array.from(document.querySelectorAll('#captcha__frame *, #captcha__element *')).slice(0,25).map(function(e){return [e.tagName,e.id||'',(e.className||'').toString().slice(0,30)];})})")
    for (c2, org, fid) in reversed(capctxs()[-8:]):
        v = await ev(INSP, c2)
        print('AFT', c2, str(v)[:1400], flush=True)
    print('NET', json.dumps(netlist()[-10:])[:900], flush=True)

    aq = audio_reqs()
    print('AUDREQS', len(aq), json.dumps(aq)[:600], flush=True)
    saved = []
    for (rid, u2, mt) in aq[-3:]:
        rb = await call('Network.getResponseBody', {'requestId': rid}, 30)
        if 'result' in rb:
            b64 = rb['result'].get('base64Encoded')
            body = rb['result'].get('body', '')
            data = base64.b64decode(body) if b64 else body.encode('utf8', 'replace')
            print('AUDIOBODY', len(data), data[:8].hex(), u2[:70], flush=True)
            nm = 'a_audio_%s_%d.bin' % (TAG, int(time.time()))
            print('AUPLOAD', up_bytes(data, nm), 'len', len(data), flush=True)
            saved.append({'url': u2, 'len': len(data), 'name': nm})
        else:
            print('AUDIOBODY_ERR', json.dumps(rb)[:200], flush=True)

    # fallback: pull audio element bytes from inside the iframe via fetch -> base64
    if not saved:
        FETCHJS = ("(async function(){try{var a=document.querySelector('audio');if(!a)return 'NOAUDIO';"
                   "var s=a.currentSrc||a.src||'';if(!s)return 'NOSRC';var r=await fetch(s);var b=await r.arrayBuffer();"
                   "var u=new Uint8Array(b);var out='';for(var i=0;i<u.length;i+=32768){out+=String.fromCharCode.apply(null,u.subarray(i,i+32768));}"
                   "return 'B64:'+u.length+':'+btoa(out);}catch(e){return 'ERR:'+e.message;}})()")
        v = await eva(FETCHJS, cid)
        print('FETCHAUDIO', (str(v)[:80] + '...len=' + str(len(v) if isinstance(v, str) else -1)), flush=True)
        if isinstance(v, str) and v.startswith('B64:'):
            parts = v.split(':', 2)
            data = base64.b64decode(parts[2])
            nm = 'a_audiojs_%s_%d.bin' % (TAG, int(time.time()))
            print('AUPLOAD', up_bytes(data, nm), 'len', len(data), flush=True)
            saved.append({'url': 'jsfetch', 'len': len(data), 'name': nm})

    st = {'cdp_port': port, 'proxy_port': PROXY_PORT, 'cid': cid, 'ts': int(time.time()), 'tag': TAG,
          'state': state, 'audio': saved, 'url': await ev('location.href')}
    open(OUT + '/state_' + TAG + '.json', 'w').write(json.dumps(st))
    print('ASTATE', json.dumps(st)[:400], flush=True)
    print('DONE', flush=True)


try:
    asyncio.get_event_loop().run_until_complete(main())
except Exception:
    print('EXC ' + traceback.format_exc()[-800:], flush=True)
