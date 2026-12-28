import asyncio, os, sys, json, time, base64, subprocess, traceback, urllib.request, random, socket, threading, string
import websockets

OUT = '/tmp/t30279'
PROF = OUT + '/prof_s1'
PORT = 9400 + random.randint(0, 300)
P_PORT = 25000 + random.randint(0, 900)
REGION = 'any'
SESS = 's1' + ''.join(random.choices(string.ascii_lowercase + string.digits, k=7))
UP_HOST, UP_PORT = 'us.udealproxy.com', 6666
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36'
STEALTH = "Object.defineProperty(navigator,'webdriver',{get:()=>undefined});Object.defineProperty(navigator,'languages',{get:()=>['en-US','en']});window.chrome=window.chrome||{runtime:{}};"

EVENTS = []
PENDING = {}
ID = [0]
WS = [None]
RECONN = [0]


def sh(c, t=20):
    try:
        return subprocess.run(c, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=t).stdout.decode('utf8', 'replace')
    except Exception as e:
        return 'ERR ' + repr(e)


def up_bytes(data, name):
    p = OUT + '/' + name
    open(p, 'wb').write(data)
    r = subprocess.run(['curl', '-sS', '-m', '120', '-F', 'file=@' + p, 'https://tmpfiles.org/api/v1/upload'],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=150)
    t = r.stdout.decode('utf8', 'replace').strip()
    try:
        j = json.loads(t)
        return 'tmp:' + j['data']['url'].replace('tmpfiles.org/', 'tmpfiles.org/dl/')
    except Exception:
        return 'ERR ' + t[:100]


# ---------- embedded forward proxy (CONNECT) ----------
def up_connect(target):
    last = None
    for attempt in range(6):
        try:
            s = socket.create_connection((UP_HOST, UP_PORT), timeout=30)
            s.settimeout(30)
            user = 'userId-1906-custom-6459-region-%s-session-%s-sessTime-30-switch-0' % (REGION, SESS)
            auth = base64.b64encode(('%s:ddWehL' % user).encode()).decode()
            req = ('CONNECT %s HTTP/1.1\r\nHost: %s\r\nProxy-Authorization: Basic %s\r\n\r\n' % (target, target, auth))
            s.sendall(req.encode())
            buf = b''
            while b'\r\n\r\n' not in buf:
                d = s.recv(4096)
                if not d:
                    break
                buf += d
            head, _, rest = buf.partition(b'\r\n\r\n')
            st = head.split(b'\r\n')[0] if head else b''
            if b'200' in st:
                return s, rest
            last = st
            s.close()
        except Exception as e:
            last = repr(e)[:80]
        time.sleep(0.6)
    raise RuntimeError('up_fail %r' % last)


def handle_cli(cli):
    try:
        cli.settimeout(30)
        buf = b''
        while b'\r\n\r\n' not in buf:
            d = cli.recv(4096)
            if not d:
                return
            buf += d
        head, _, rest = buf.partition(b'\r\n\r\n')
        line = head.split(b'\r\n')[0].decode(errors='replace')
        parts = line.split()
        if len(parts) < 2 or parts[0] != 'CONNECT':
            cli.sendall(b'HTTP/1.1 405 Bad\r\n\r\n')
            return
        target = parts[1]
        up, ur = up_connect(target)

        # drain any bytes already sent by client after CONNECT header
        if rest:
            up.sendall(rest)
        cli.sendall(b'HTTP/1.1 200 Connection Established\r\n\r\n')
        if ur:
            cli.sendall(ur)

        def fwd(src, dst):
            try:
                while True:
                    d = src.recv(65536)
                    if not d:
                        break
                    dst.sendall(d)
            except Exception:
                pass
            try:
                dst.shutdown(socket.SHUT_WR)
            except Exception:
                pass

        t = threading.Thread(target=fwd, args=(cli, up), daemon=True)
        t.start()
        fwd(up, cli)
    except Exception as e:
        print('P_ERR', repr(e)[:90], flush=True)
    finally:
        try:
            cli.close()
        except Exception:
            pass


def start_proxy():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(('127.0.0.1', P_PORT))
    srv.listen(128)

    def loop():
        while True:
            c, _ = srv.accept()
            threading.Thread(target=handle_cli, args=(c,), daemon=True).start()
    threading.Thread(target=loop, daemon=True).start()
    print('PROXY_UP', P_PORT, REGION, SESS, flush=True)


# ---------- CDP ----------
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


def page_ws_url():
    try:
        with urllib.request.urlopen('http://127.0.0.1:%d/json/list' % PORT, timeout=5) as f:
            d = json.loads(f.read().decode())
        for t in d:
            if t.get('type') == 'page':
                return t.get('webSocketDebuggerUrl')
    except Exception:
        return None
    return None


async def ensure_ws():
    for i in range(15):
        try:
            if WS[0] is not None:
                try:
                    await WS[0].close()
                except Exception:
                    pass
            u = page_ws_url()
            if not u:
                await asyncio.sleep(2)
                continue
            WS[0] = await websockets.connect(u, max_size=60 * 1024 * 1024, ping_interval=None)
            asyncio.ensure_future(reader(WS[0]))
            await call('Runtime.enable')
            await call('Page.enable')
            await call('Network.enable')
            RECONN[0] += 1
            return True
        except Exception as e:
            print('ensure_ws_err', repr(e)[:100], flush=True)
            await asyncio.sleep(2)
    return False


async def call(method, params=None, timeout=40):
    ID[0] += 1
    mid = ID[0]
    msg = {'id': mid, 'method': method, 'params': params or {}}
    f = asyncio.get_event_loop().create_future()
    PENDING[mid] = f
    try:
        await WS[0].send(json.dumps(msg))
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


async def ev(expr, ctx=None, timeout=40, awaitp=False):
    p = {'expression': expr, 'returnByValue': True, 'awaitPromise': awaitp}
    if ctx:
        p['contextId'] = ctx
    r = await call('Runtime.evaluate', p, timeout)
    try:
        return r['result']['result'].get('value')
    except Exception:
        return 'EVAL_ERR ' + json.dumps(r)[:180]


async def ev_safe(expr, ctx=None, timeout=40, awaitp=False):
    v = await ev(expr, ctx, timeout, awaitp)
    if isinstance(v, str) and v.startswith('EVAL_ERR'):
        print('  ws_lost', v[:120], flush=True)
        ok = await ensure_ws()
        print('  recon', ok, flush=True)
        await asyncio.sleep(0.5)
        v = await ev(expr, ctx, timeout, awaitp)
    return v


def capctxs(since=0):
    out = []
    for e in EVENTS[since:]:
        if e.get('method') == 'Runtime.executionContextCreated':
            c = e['params'].get('context', {})
            if 'captcha-delivery' in (c.get('origin') or ''):
                out.append((c.get('id'), c.get('origin'), c.get('auxData', {}).get('frameId', '')[:8], c.get('name')))
    return out


async def main():
    print('START', time.strftime('%H:%M:%S'), flush=True)
    print('CHROMIUM', sh('/usr/lib/chromium/chromium --version').strip(), flush=True)
    start_proxy()
    sh("rm -rf %s" % PROF)
    logf = open(OUT + '/s1_chrome.log', 'wb')
    subprocess.Popen(['/usr/lib/chromium/chromium', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu',
                      '--disable-blink-features=AutomationControlled',
                      '--disable-features=site-per-process,IsolateOrigins',
                      '--window-size=1366,900', '--proxy-server=http://127.0.0.1:%d' % P_PORT,
                      '--user-data-dir=' + PROF, '--remote-debugging-port=%d' % PORT, 'about:blank'],
                     stdout=logf, stderr=logf, preexec_fn=os.setsid)
    u = None
    for i in range(60):
        u = page_ws_url()
        if u:
            break
        await asyncio.sleep(2)
    print('WSURL', bool(u), flush=True)
    if not u:
        return
    WS[0] = await websockets.connect(u, max_size=60 * 1024 * 1024, ping_interval=None)
    asyncio.ensure_future(reader(WS[0]))
    for m, p in (('Page.enable', {}), ('Runtime.enable', {}), ('Network.enable', {}), ('Log.enable', {})):
        await call(m, p)
    await call('Emulation.setUserAgentOverride', {'userAgent': UA})
    await call('Page.addScriptToEvaluateOnNewDocument', {'source': STEALTH})
    await call('Page.navigate', {'url': 'https://tango-portal.tangocard.com/login'})

    state = None
    for i in range(20):
        await asyncio.sleep(1.5)
        mainlen = await ev_safe('document.documentElement.outerHTML.length')
        cc = capctxs()
        kind = None
        for (cid, org, fid, nm) in cc[-6:]:
            t = await ev("(document.body?document.body.innerText:'').slice(0,120)", cid)
            if isinstance(t, str) and ('Slide right' in t or 'Verification Required' in t):
                kind = 'SLIDER'; break
            if isinstance(t, str) and ('temporarily restricted' in t or 'blocked' in t.lower()):
                kind = 'HARD'; break
        print('p%d len=%s ctxs=%d kind=%s rc=%d' % (i, mainlen, len(cc), kind, RECONN[0]), flush=True)
        if kind in ('SLIDER', 'HARD'):
            state = kind; break
        if isinstance(mainlen, int) and mainlen > 3000 and not cc:
            state = 'CLEAN'; break
    print('STATE', state, 'MAINLEN', await ev_safe('document.documentElement.outerHTML.length'), flush=True)

    if state != 'SLIDER':
        html = await ev_safe('document.documentElement.outerHTML')
        if isinstance(html, str):
            print('MAINHTML_LEN', len(html), 'SNIP', html[:200].replace('\n', ' '), flush=True)
            print('DUMP main', up_bytes(html.encode(), 's1_main.html'), flush=True)
        print('DONE', flush=True)
        return

    # ---------- SLIDER: dump html & geo ----------
    cc = capctxs()
    print('CTXCAP', json.dumps(cc)[:300], flush=True)
    GEOJS = ("(function(){function q(s){var e=document.querySelector(s);if(!e)return null;var r=e.getBoundingClientRect();return [Math.round(r.left*10)/10,Math.round(r.top*10)/10,Math.round(r.width*10)/10,Math.round(r.height*10)/10];}"
             "return JSON.stringify({u:location.href.slice(0,150),vw:innerWidth,vh:innerHeight,cls:document.body?document.body.className:'',"
             "sl:q('.slider'),tg:q('.sliderTarget'),bg:q('.sliderbg'),ct:q('.sliderContainer'),"
             "aud:q('#captcha__audio__button'),aud2:q('.captcha__audio__button'),puz:q('#captcha__puzzle__button'),"
             "txt:(document.body?document.body.innerText:'').slice(0,300)});})()")
    best = None
    for (cid, org, fid, nm) in reversed(cc[-6:]):
        d = await ev(GEOJS, cid)
        print('GEO_CTX', cid, str(d)[:400], flush=True)
        if isinstance(d, str) and d.startswith('{') and ('slider' in d or 'aud' in d):
            try:
                j = json.loads(d)
                if j.get('sl'):
                    best = (cid, j); break
            except Exception:
                pass
    if not best:
        print('NO_SLIDER_CTX', flush=True)
        print('DONE', flush=True)
        return
    cid, geo = best
    print('GEO0', json.dumps(geo)[:500], flush=True)

    html = await ev_safe('document.documentElement.outerHTML', cid)
    if isinstance(html, str):
        open(OUT + '/s1_frame.html', 'w').write(html)
        print('FRAMEHTML_LEN', len(html), flush=True)
        print('DUMP frame', up_bytes(html.encode(), 's1_frame.html'), flush=True)
    mainhtml = await ev_safe('document.documentElement.outerHTML')
    if isinstance(mainhtml, str):
        print('DUMP main', up_bytes(mainhtml.encode(), 's1_main.html'), flush=True)

    # list scripts in captcha doc
    sc = await ev_safe("JSON.stringify(Array.from(document.scripts).map(function(s){return s.src?('SRC '+s.src):('INLINE '+s.textContent.length)}))", cid)
    print('SCRIPTS', str(sc)[:400], flush=True)

    # ---------- click audio button ----------
    aud = geo.get('aud') or geo.get('aud2')
    if aud:
        ax = aud[0] + aud[2] / 2.0
        ay = aud[1] + aud[3] / 2.0
        print('CLICK_AUDIO', ax, ay, flush=True)
        await call('Input.dispatchMouseEvent', {'type': 'mouseMoved', 'x': ax, 'y': ay, 'buttons': 0, 'button': 'none'})
        await asyncio.sleep(0.2)
        await call('Input.dispatchMouseEvent', {'type': 'mousePressed', 'x': ax, 'y': ay, 'button': 'left', 'buttons': 1, 'clickCount': 1})
        await asyncio.sleep(0.08)
        await call('Input.dispatchMouseEvent', {'type': 'mouseReleased', 'x': ax, 'y': ay, 'button': 'left', 'buttons': 0, 'clickCount': 1})
        await asyncio.sleep(2.5)
        # dump new state
        for (cid2, org, fid, nm) in reversed(capctxs()[-6:]):
            t = await ev("(document.body?document.body.innerText:'').slice(0,400)", cid2)
            print('AFTER_AUDIO_CTX', cid2, str(t)[:300].replace('\n', ' | '), flush=True)
            a = await ev("JSON.stringify({audios:Array.from(document.querySelectorAll('audio')).map(function(a){return [a.src,(a.currentSrc||'')]}),inputs:Array.from(document.querySelectorAll('input')).map(function(i){return [i.type,i.name,i.id,i.placeholder]}),btns:Array.from(document.querySelectorAll('button')).map(function(b){return [b.id,b.className,b.innerText.slice(0,30)]})})", cid2)
            print('AUDIO_DOM', str(a)[:700], flush=True)
            h2 = await ev('document.documentElement.outerHTML', cid2)
            if isinstance(h2, str):
                print('DUMP frame2', up_bytes(h2.encode(), 's1_frame2.html'), flush=True)
                break
        # collect audio-related network urls
        urls = []
        for e in EVENTS:
            if e.get('method') == 'Network.requestWillBeSent':
                u2 = e['params'].get('request', {}).get('url', '')
                if 'captcha-delivery' in u2:
                    urls.append(u2[:200])
        print('NET_URLS', json.dumps(urls[-25:])[:1600], flush=True)
    else:
        print('NO_AUDIO_BTN', flush=True)

    print('DONE', flush=True)


try:
    asyncio.get_event_loop().run_until_complete(main())
except Exception:
    print('EXC ' + traceback.format_exc()[-900:], flush=True)
