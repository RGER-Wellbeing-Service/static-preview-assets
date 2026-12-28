import asyncio, os, sys, json, time, base64, subprocess, traceback, urllib.request, random, socket, threading, string
import websockets

OUT = '/tmp/t30279'
PROF = OUT + '/prof_a'
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36'
STEALTH = "Object.defineProperty(navigator,'webdriver',{get:()=>undefined});Object.defineProperty(navigator,'languages',{get:()=>['en-US','en']});window.chrome=window.chrome||{runtime:{}};"
REGION = sys.argv[1] if len(sys.argv) > 1 else 'jp'
SESS = sys.argv[2] if len(sys.argv) > 2 else ('a' + ''.join(random.choices(string.ascii_lowercase + string.digits, k=7)))
UP_HOST, UP_PORT = 'us.udealproxy.com', 6666

EVENTS = []
PENDING = {}
ID = [0]
WS = [None]
RECONN = [0]
PSTAT = {'ok': 0, 'fail': 0}
P_PORT = [0]


def sh(c, t=20):
    try:
        return subprocess.run(c, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=t).stdout.decode('utf8', 'replace')
    except Exception as e:
        return 'ERR ' + repr(e)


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
        return 'ERR ' + t[:100]


# ---------- embedded forward proxy (CONNECT) ----------
def up_connect(target):
    last = None
    for attempt in range(4):
        try:
            s = socket.create_connection((UP_HOST, UP_PORT), timeout=25)
            s.settimeout(25)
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
            last = repr(e)[:60]
        time.sleep(0.5)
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
        try:
            up, ur = up_connect(target)
            PSTAT['ok'] += 1
        except Exception as e:
            PSTAT['fail'] += 1
            print('PFAIL', target[:40], repr(e)[:60], flush=True)
            cli.sendall(b'HTTP/1.1 502 Bad\r\n\r\n')
            return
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
    except Exception:
        pass
    finally:
        try:
            cli.close()
        except Exception:
            pass


def start_proxy():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(('127.0.0.1', 0))
    P_PORT[0] = srv.getsockname()[1]
    srv.listen(128)

    def loop():
        while True:
            c, _ = srv.accept()
            threading.Thread(target=handle_cli, args=(c,), daemon=True).start()
    threading.Thread(target=loop, daemon=True).start()
    print('PROXY_UP', P_PORT[0], REGION, SESS, flush=True)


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


def free_port():
    for _ in range(20):
        p = random.randint(20000, 40000)
        s = socket.socket()
        try:
            s.bind(('127.0.0.1', p))
            s.close()
            return p
        except Exception:
            s.close()
    return 0


CDP_PORT = free_port()


def page_ws_url():
    try:
        with urllib.request.urlopen('http://127.0.0.1:%d/json/list' % CDP_PORT, timeout=5) as f:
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


async def ev(expr, ctx=None, timeout=40):
    p = {'expression': expr, 'returnByValue': True, 'awaitPromise': False}
    if ctx:
        p['contextId'] = ctx
    r = await call('Runtime.evaluate', p, timeout)
    try:
        return r['result']['result'].get('value')
    except Exception:
        return 'EVAL_ERR ' + json.dumps(r)[:180]


async def ev_safe(expr, ctx=None, timeout=40):
    v = await ev(expr, ctx, timeout)
    if isinstance(v, str) and v.startswith('EVAL_ERR'):
        print('  ws_lost', v[:120], flush=True)
        ok = await ensure_ws()
        print('  recon', ok, flush=True)
        await asyncio.sleep(0.5)
        v = await ev(expr, ctx, timeout)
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
    print('START', time.strftime('%H:%M:%S'), 'CDP', CDP_PORT, flush=True)
    print('CHROMIUM', sh('/usr/lib/chromium/chromium --version').strip()[:60], flush=True)
    sh("pkill -9 -f '/usr/lib/chromium/chromium' || true")
    time.sleep(0.6)
    start_proxy()
    sh("rm -rf %s" % PROF)
    os.makedirs(PROF, exist_ok=True)
    logf = open(OUT + '/a_chrome.log', 'wb')
    subprocess.Popen(['/usr/lib/chromium/chromium', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu',
                      '--disable-blink-features=AutomationControlled',
                      '--disable-features=site-per-process,IsolateOrigins',
                      '--window-size=1366,900', '--proxy-server=http://127.0.0.1:%d' % P_PORT[0],
                      '--user-data-dir=' + PROF, '--remote-debugging-port=%d' % CDP_PORT, 'about:blank'],
                     stdout=logf, stderr=logf, preexec_fn=os.setsid)
    u = None
    for i in range(40):
        u = page_ws_url()
        if u:
            break
        await asyncio.sleep(1.5)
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
    cid = None
    for i in range(24):
        await asyncio.sleep(2)
        mainlen = await ev_safe('document.documentElement.outerHTML.length')
        cc = capctxs()
        kind = None
        for (c2, org, fid, nm) in cc[-6:]:
            t = await ev("(document.body?document.body.innerText:'').slice(0,200)", c2)
            if isinstance(t, str) and ('temporarily restricted' in t or 'hard-block' in t):
                kind = 'HARD'; cid = c2; break
            if isinstance(t, str) and ('Slide right' in t or 'Verification' in t or 'hear' in t.lower()):
                kind = 'SLIDER'; cid = c2; break
        print('p%d len=%s ctxs=%d kind=%s nok=%d nfail=%d' % (i, mainlen, len(cc), kind, PSTAT['ok'], PSTAT['fail']), flush=True)
        if kind:
            state = kind
            break
        if isinstance(mainlen, int) and mainlen > 3000 and not cc:
            state = 'CLEAN'
            break
    print('STATE', state, flush=True)
    if state != 'SLIDER':
        html = await ev_safe('document.documentElement.outerHTML')
        print('MAINLEN', len(html) if isinstance(html, str) else html, flush=True)
        if isinstance(html, str):
            print('MAINSNIP', html[:200].replace('\n', ' '), flush=True)
        for (c2, org, fid, nm) in capctxs()[-4:]:
            t = await ev("(document.body?document.body.innerText:'').slice(0,160)", c2)
            print('CTXT', c2, str(t)[:160].replace('\n', ' | '), flush=True)
        print('DONE', flush=True)
        if state == 'HARD':
            sh("pkill -9 -f '/usr/lib/chromium/chromium' || true")
        return

    # ---- SLIDER ----
    GEOJS = ("(function(){function q(s){var e=document.querySelector(s);if(!e)return null;var r=e.getBoundingClientRect();return [Math.round(r.left*10)/10,Math.round(r.top*10)/10,Math.round(r.width*10)/10,Math.round(r.height*10)/10];}"
             "return JSON.stringify({u:location.href.slice(0,120),vw:innerWidth,vh:innerHeight,cls:document.body?document.body.className:'',"
             "sl:q('.slider'),tg:q('.sliderTarget'),bg:q('.sliderbg'),ct:q('.sliderContainer'),"
             "aud:q('#captcha__audio__button')||q('.captcha__audio__button'),puz:q('#captcha__puzzle__button')||q('.captcha__puzzle__button'),"
             "txt:(document.body?document.body.innerText:'').slice(0,250)});})()")
    geo = None
    for (c2, org, fid, nm) in reversed(capctxs()[-6:]):
        d = await ev(GEOJS, c2)
        print('GEO', c2, str(d)[:260], flush=True)
        if isinstance(d, str) and d.startswith('{'):
            try:
                j = json.loads(d)
                if j.get('sl') or j.get('aud'):
                    geo = j; cid = c2; break
            except Exception:
                pass
    if geo is None:
        print('NOGEO', flush=True)
        print('DONE', flush=True)
        return
    print('GEO0', json.dumps(geo)[:400], flush=True)
    html = await ev_safe('document.documentElement.outerHTML', cid)
    if isinstance(html, str):
        open(OUT + '/a_frame.html', 'w').write(html)
        print('FRAME_LEN', len(html), flush=True)
        print('DUMP html', up_bytes(html.encode(), 'a_frame.html'), flush=True)

    aud = geo.get('aud')
    if not aud:
        print('NOAUDIO', flush=True)
        print('DONE', flush=True)
        return
    ax = aud[0] + aud[2] / 2.0
    ay = aud[1] + aud[3] / 2.0
    print('CLICK_AUDIO', round(ax, 1), round(ay, 1), flush=True)
    await call('Input.dispatchMouseEvent', {'type': 'mouseMoved', 'x': ax, 'y': ay, 'buttons': 0, 'button': 'none'})
    await asyncio.sleep(0.25)
    await call('Input.dispatchMouseEvent', {'type': 'mousePressed', 'x': ax, 'y': ay, 'button': 'left', 'buttons': 1, 'clickCount': 1})
    await asyncio.sleep(0.09)
    await call('Input.dispatchMouseEvent', {'type': 'mouseReleased', 'x': ax, 'y': ay, 'button': 'left', 'buttons': 0, 'clickCount': 1})
    await asyncio.sleep(3.0)

    # dump state after click
    for (c2, org, fid, nm) in reversed(capctxs()[-6:]):
        t = await ev("(document.body?document.body.innerText:'').slice(0,300)", c2)
        print('AFT_T', c2, str(t)[:240].replace('\n', ' | '), flush=True)
        a = await ev("JSON.stringify({au:Array.from(document.querySelectorAll('audio,video')).map(function(x){return [x.tagName,x.src||x.currentSrc||'',x.duration]}),"
                     "inp:Array.from(document.querySelectorAll('input')).map(function(i){return [i.type,i.id,i.name,(i.className||'').slice(0,30),i.placeholder||'']}),"
                     "btn:Array.from(document.querySelectorAll('button')).map(function(b){return [b.id,(b.className||'').slice(0,30),(b.innerText||'').slice(0,24)]})})", c2)
        print('AFT_D', str(a)[:600], flush=True)
        h2 = await ev('document.documentElement.outerHTML', c2)
        if isinstance(h2, str):
            open(OUT + '/a_frame2.html', 'w').write(h2)
            print('DUMP html2', up_bytes(h2.encode(), 'a_frame2.html'), flush=True)
            break

    # collect captcha network urls & audio bodies
    urls = []
    audreqs = []
    for e in EVENTS:
        if e.get('method') == 'Network.responseReceived':
            p = e['params']
            r = p.get('response', {})
            u2 = r.get('url', '')
            mt = (r.get('mimeType') or '')
            if 'captcha-delivery' in u2 or 'tangocard' in u2:
                urls.append([r.get('status'), u2[:150], mt[:30]])
            if 'audio' in u2.lower() or mt.startswith('audio') or any(x in u2.lower() for x in ('.mp3', '.wav', '.ogg')):
                audreqs.append((p.get('requestId'), u2[:200], mt))
    print('NURLS', len(urls), json.dumps(urls[-10:])[:900], flush=True)
    print('AUDREQS', len(audreqs), json.dumps(audreqs)[:400], flush=True)
    for (rid, u2, mt) in audreqs[-3:]:
        rb = await call('Network.getResponseBody', {'requestId': rid}, 30)
        if 'result' in rb:
            b64 = rb['result'].get('base64Encoded')
            body = rb['result'].get('body', '')
            data = base64.b64decode(body) if b64 else body.encode('utf8', 'replace')
            print('AUDIOBODY', len(data), data[:8].hex(), u2[:80], flush=True)
            nm = 'a_audio_' + str(int(time.time())) + '.bin'
            print('DUMP audio', up_bytes(data, nm), 'len', len(data), flush=True)
        else:
            print('AUDIOBODY_ERR', json.dumps(rb)[:200], flush=True)

    st = {'p_port': P_PORT[0], 'cdp_port': CDP_PORT, 'sess': SESS, 'region': REGION, 'prof': PROF,
          'cid': cid, 'ts': int(time.time())}
    open(OUT + '/a_state.json', 'w').write(json.dumps(st))
    print('ASTATE', json.dumps(st), flush=True)
    print('DONE', flush=True)


try:
    asyncio.get_event_loop().run_until_complete(main())
except Exception:
    print('EXC ' + traceback.format_exc()[-700:], flush=True)
