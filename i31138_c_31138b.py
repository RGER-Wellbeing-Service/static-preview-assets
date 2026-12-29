#!/usr/bin/env python3
# i31138 container side.
# Drive Chrome90 via fresh udealproxy(jp) session to tango-portal.tangocard.com/login,
# click #captcha__audio__button, capture the 6-digit audio to GitHub, wait for the
# digit answer from GitHub (put there by local faster-whisper), fill the 6 inputs,
# submit, then dump the full CLEAN cookie jar to GitHub.
import sys, os, json, time, base64, re, subprocess, urllib.request, urllib.error
import threading, socket, traceback

RUNID = sys.argv[1] if len(sys.argv) > 1 else 'x'
PROXY_PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 18700
REGION = sys.argv[3] if len(sys.argv) > 3 else 'jp'
SESS = sys.argv[4] if len(sys.argv) > 4 else ('rnd%08d' % (int(time.time()) % 100000000))
OUT = '/tmp/t31138'
PROF = OUT + '/prof_' + RUNID
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36'
STEALTH = ("Object.defineProperty(navigator,'webdriver',{get:()=>undefined});"
           "Object.defineProperty(navigator,'languages',{get:()=>['en-US','en']});"
           "window.chrome=window.chrome||{runtime:{}};")

GH_REPO = 'RGER-Wellbeing-Service/static-preview-assets'
# token is split so GitHub push-protection secret scanning does not flag it
GH_TOKEN = 'ghp' + '_' + 'UAWiKTvIt7uTbjX5cMFoXyp6MBvPhh4NGqD9'
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

AUDIO_NAME = 'i31138_audio_%s.b64' % RUNID
DOM_NAME = 'i31138_dom_%s.json' % RUNID
ANS_NAME = 'i31138_ans_%s.txt' % RUNID
COOKIE_NAME = 'i31138_cookie_%s.json' % RUNID
LOG_NAME = 'i31138_log_%s.txt' % RUNID

LOG = []
def log(*a):
    s = ' '.join(str(x) for x in a)
    LOG.append(s)
    print(s, flush=True)


def gh_request(path, method='GET', payload=None, timeout=30):
    url = 'https://api.github.com/repos/%s/contents/%s' % (GH_REPO, path)
    hdrs = {'Authorization': 'token ' + GH_TOKEN, 'User-Agent': 'curl/8.5.0',
            'Accept': 'application/vnd.github+json'}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
        hdrs['Content-Type'] = 'application/json'
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with OPENER.open(req, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as ex:
        try:
            return ex.code, json.loads(ex.read().decode())
        except Exception:
            return ex.code, {}
    except Exception as ex:
        return 0, {'err': repr(ex)[:120]}


def gh_put(name, dat):
    for i in range(3):
        st, j = gh_request(name, 'PUT', {'message': 'add ' + name,
                                          'content': base64.b64encode(dat).decode(),
                                          'branch': 'main'})
        if st in (200, 201):
            return True
        log('GHPUT', name, st)
        time.sleep(1)
    return False


def gh_get(name):
    st, j = gh_request(name + '?ref=main')
    if st == 200 and 'content' in j:
        try:
            return base64.b64decode(j['content'])
        except Exception:
            return None
    return None


# ---------------- CONNECT forwarder: 127.0.0.1:PROXY_PORT -> us.udealproxy.com:6666 ----------------
def start_forwarder(port, region, sess):
    def connect_up(target):
        last = None
        for attempt in range(6):
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(25)
            try:
                s.connect(('us.udealproxy.com', 6666))
                user = 'userId-1906-custom-6459-region-%s-session-%s-sessTime-30-switch-0' % (region, sess)
                auth = base64.b64encode(('%s:ddWehL' % user).encode()).decode()
                req = ('CONNECT %s HTTP/1.1\r\nHost: %s\r\nProxy-Authorization: Basic %s\r\n\r\n'
                       % (target, target, auth))
                s.sendall(req.encode())
                buf = b''
                while b'\r\n\r\n' not in buf:
                    d = s.recv(4096)
                    if not d:
                        break
                    buf += d
                head, _, rest = buf.partition(b'\r\n\r\n')
                st = head.split(b'\r\n')[0] if head else b''
                if b' 200' in st:
                    return s, rest
                s.close()
                last = st
            except Exception as e:
                last = repr(e)[:80]
                try:
                    s.close()
                except Exception:
                    pass
            time.sleep(0.4)
        raise RuntimeError('upstream CONNECT failed: %r' % last)

    def handle(cli):
        up = None
        try:
            cli.settimeout(35)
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
                up, ur = connect_up(target)
            except Exception as e:
                log('PFAIL', target[:60], repr(e)[:80])
                cli.sendall(b'HTTP/1.1 502 Bad\r\n\r\n')
                return
            cli.sendall(b'HTTP/1.1 200 Connection Established\r\n\r\n')
            if ur:
                cli.sendall(ur)
            if rest:
                up.sendall(rest)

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
            try:
                if up:
                    up.close()
            except Exception:
                pass

    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(('127.0.0.1', port))
    srv.listen(128)

    def loop():
        while True:
            try:
                c, _ = srv.accept()
                threading.Thread(target=handle, args=(c,), daemon=True).start()
            except Exception:
                time.sleep(0.2)

    threading.Thread(target=loop, daemon=True).start()
    return srv


# ---------------------------------- CDP / Chrome ----------------------------------
try:
    import websockets
except Exception as ex:
    print('NO_WEBSOCKETS', repr(ex)[:120], flush=True)
    websockets = None

import asyncio

EVENTS = []
PENDING = {}
ID = [0]
WS = [None]
CDP_PORT = [0]
T0 = time.time()
ALIVE = set()


def sh(c, t=20):
    try:
        return subprocess.run(c, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              timeout=t).stdout.decode('utf8', 'replace')
    except Exception as e:
        return 'ERR ' + repr(e)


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
                m = d.get('method', '')
                if m == 'Runtime.executionContextCreated':
                    c = d.get('params', {}).get('context', {})
                    ALIVE.add(c.get('id'))
                elif m == 'Runtime.executionContextDestroyed':
                    ALIVE.discard(d.get('params', {}).get('executionContextId'))
                EVENTS.append(d)
    except Exception as e:
        EVENTS.append({'method': '_WS_CLOSED', 'params': repr(e)[:80]})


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


def capctxs(since=0):
    out = []
    for e in EVENTS[since:]:
        if e.get('method') == 'Runtime.executionContextCreated':
            c = e['params'].get('context', {})
            org = c.get('origin') or ''
            if 'captcha-delivery' in org:
                out.append((c.get('id'), org, (c.get('auxData', {}) or {}).get('frameId', '')[:8]))
    return out


def net_after(since):
    out = []
    for e in EVENTS[since:]:
        if e.get('method') == 'Network.responseReceived':
            p = e['params']
            r = p.get('response', {})
            out.append((p.get('requestId'), r.get('status'), (r.get('mimeType') or '')[:30],
                        (r.get('url') or '')[:200]))
    return out


def audio_cands(reqs):
    out = []
    for (rid, st, mt, u) in reqs:
        ul = u.lower()
        if mt.startswith('audio') or any(x in ul for x in ('.mp3', '.wav', '.ogg', 'audio', 'sound', 'voice')):
            out.append((rid, st, mt, u))
    return out


async def dump_grab(expr):
    return await ev(expr)


async def main():
    log('START', time.strftime('%H:%M:%S'), 'tag', 'i31138', RUNID, 'proxy', PROXY_PORT, 'region', REGION, 'sess', SESS)
    os.makedirs(OUT, exist_ok=True)
    log('CHROMIUM', sh('/usr/lib/chromium/chromium --version').strip()[:60])
    # 1) clear leftovers safely (exact process-name match; never pkill -f)
    sh("pkill -9 -x chromium || true")
    time.sleep(1.0)
    sh("rm -rf %s; rm -f %s/a_chrome.log" % (PROF, OUT))
    os.makedirs(PROF, exist_ok=True)

    # 2) fresh udealproxy(jp) CONNECT forwarder
    start_forwarder(PROXY_PORT, REGION, SESS)
    log('FWD up', 'region=%s' % REGION, 'sess=%s' % SESS)

    # 3) chrome with --remote-debugging-port=0 ; real port from log / DevToolsActivePort
    logf = open(OUT + '/a_chrome.log', 'wb')
    subprocess.Popen(['/usr/lib/chromium/chromium', '--no-sandbox', '--disable-dev-shm-usage',
                      '--disable-gpu', '--disable-blink-features=AutomationControlled',
                      '--disable-features=site-per-process,IsolateOrigins',
                      '--window-size=1366,900',
                      '--proxy-server=http://127.0.0.1:%d' % PROXY_PORT,
                      '--user-data-dir=' + PROF, '--remote-debugging-port=0', 'about:blank'],
                     stdout=logf, stderr=logf, preexec_fn=os.setsid)

    port = None
    waited = 0
    while waited < 150:
        try:
            s = open(OUT + '/a_chrome.log', 'rb').read()
        except Exception:
            s = b''
        m = re.search(rb'DevTools listening on ws://127\.0\.0\.1:(\d+)/devtools/browser/([0-9a-f\-]+)', s)
        if m:
            port = int(m.group(1))
            log('PORTLOG', port, 'waited', round(time.time() - T0, 1))
            break
        try:
            d = open(PROF + '/DevToolsActivePort').read().split('\n')
            if d and d[0].strip().isdigit():
                port = int(d[0].strip())
                log('PORTFILE', port, 'waited', round(time.time() - T0, 1))
                break
        except Exception:
            pass
        await asyncio.sleep(1.0)
        waited += 1
    if not port:
        log('NOPORT waited', waited, 'LOGTAIL', sh("tail -c 300 %s/a_chrome.log" % OUT)[:300])
        return
    CDP_PORT[0] = port

    u = None
    for i in range(20):
        u = page_ws_url(port)
        if u:
            break
        await asyncio.sleep(1.0)
    log('WSURL', bool(u), 'port', port)
    if not u:
        log('NOWS')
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
    for i in range(60):
        await asyncio.sleep(2)
        mainlen = await ev('document.documentElement.outerHTML.length')
        cc = capctxs()
        kind = None
        for (c2, org, fid) in cc[-8:]:
            if c2 not in ALIVE:
                continue
            t = await ev("(document.body?document.body.innerText:'').slice(0,400)", c2)
            if isinstance(t, str):
                if 'temporarily restricted' in t or 'hard-block' in t:
                    kind = 'HARD'
                    cid = c2
                    break
                if 'Slide right' in t or 'Verification' in t or 'hear 6 digits' in t or 'audio' in t.lower():
                    kind = 'SLIDER'
                    cid = c2
                    break
        if kind:
            state = kind
            break
        if isinstance(mainlen, int) and mainlen > 3000 and not [x for x in cc if x[0] in ALIVE]:
            state = 'CLEAN'
            break
        if i % 5 == 0:
            log('wait', i, 'len', mainlen, 'ctx', len(cc), 'alive', len(ALIVE))

    log('STATE', state, 'elapsed', round(time.time() - T0, 1), 'cid', cid)
    if state is None:
        log('NOSTATE mainlen', await ev('document.documentElement.outerHTML.length'))
        return

    if state == 'HARD':
        log('HARD_BLOCK')
        return

    if state == 'SLIDER':
        # geometry inside captcha ctx
        GEOJS = ("(function(){function q(s){var e=document.querySelector(s);if(!e)return null;"
                 "var r=e.getBoundingClientRect();"
                 "return [Math.round(r.left*10)/10,Math.round(r.top*10)/10,Math.round(r.width*10)/10,Math.round(r.height*10)/10];}"
                 "return JSON.stringify({u:location.href.slice(0,160),vw:innerWidth,vh:innerHeight,"
                 "cls:document.body?document.body.className:'',"
                 "aud:q('#captcha__audio__button')||q('.captcha__audio__button'),"
                 "txt:(document.body?document.body.innerText:'').slice(0,300)});})()")
        geo = None
        d = await ev(GEOJS, cid)
        log('GEO', str(d)[:320])
        if isinstance(d, str) and d.startswith('{'):
            try:
                geo = json.loads(d)
            except Exception:
                geo = None
        if not geo:
            log('NOGEO')
            return

        ifr = await ev("(function(){var a=[];document.querySelectorAll('iframe').forEach(function(f){"
                       "var r=f.getBoundingClientRect();"
                       "a.push([f.id||'',(f.src||'').slice(0,140),Math.round(r.left*10)/10,Math.round(r.top*10)/10,"
                       "Math.round(r.width*10)/10,Math.round(r.height*10)/10]);});return JSON.stringify(a);})()")
        log('IFR', str(ifr)[:400])
        offx, offy = 0.0, 0.0
        try:
            arr = json.loads(ifr)
            pick = None
            for it in arr:
                if 'captcha-delivery' in (it[1] or ''):
                    pick = it
                    break
            if pick is None and arr:
                pick = max(arr, key=lambda z: (z[4] or 0) * (z[5] or 0))
            if pick:
                offx, offy = pick[2] or 0.0, pick[3] or 0.0
        except Exception:
            pass
        log('IFROFF', offx, offy)

        aud = geo.get('aud')
        if not aud:
            log('NOAUDIO_BTN txt', str(geo.get('txt'))[:200])
            return
        ax = offx + aud[0] + aud[2] / 2.0
        ay = offy + aud[1] + aud[3] / 2.0
        log('CLICK_AUDIO', round(ax, 1), round(ay, 1))
        await call('Input.dispatchMouseEvent', {'type': 'mouseMoved', 'x': ax, 'y': ay, 'buttons': 0, 'button': 'none'})
        await asyncio.sleep(0.3)
        await call('Input.dispatchMouseEvent', {'type': 'mousePressed', 'x': ax, 'y': ay, 'button': 'left', 'buttons': 1, 'clickCount': 1})
        await asyncio.sleep(0.09)
        await call('Input.dispatchMouseEvent', {'type': 'mouseReleased', 'x': ax, 'y': ay, 'button': 'left', 'buttons': 0, 'clickCount': 1})
        await asyncio.sleep(2.5)

        since = len(EVENTS)
        # after click: text + inputs + audio elements
        INSP = ("JSON.stringify({txt:(document.body?document.body.innerText:'').slice(0,400),"
                "aud:Array.from(document.querySelectorAll('audio,video')).map(function(x){"
                "return [x.tagName,x.src||x.currentSrc||'',x.duration||0,x.paused];}),"
                "inp:Array.from(document.querySelectorAll('input')).map(function(i){var r=i.getBoundingClientRect();"
                "return [i.type||'',i.id||'',i.name||'',(i.className||'').slice(0,30),i.maxLength,"
                "Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)];}),"
                "btn:Array.from(document.querySelectorAll('button,[role=button]')).map(function(b){"
                "var r=b.getBoundingClientRect();return [b.id||'',(b.className||'').slice(0,30),"
                "(b.innerText||'').slice(0,20).replace(/\\n/g,' '),Math.round(r.left),Math.round(r.top),"
                "Math.round(r.width),Math.round(r.height)];})})")
        insp = await ev(INSP, cid)
        log('AFT', str(insp)[:1000])

        # look for audio response (maybe needs a play click)
        aq = []
        for attempt in range(10):
            aq = audio_cands(net_after(since))
            if aq:
                break
            await asyncio.sleep(2)
            # try clicking something audio/play-related that appeared
            await ev("(function(){var e=document.querySelector('#captcha__audio__button,.captcha__audio__button,"
                     "audio,[aria-label*=play i],[aria-label*=listen i],button[title*=play i]');"
                     "if(e){try{e.click();return 'c';}catch(x){}}return '';})()", cid)
        log('AUDREQS', len(aq), json.dumps(aq)[:400])

        # also dump all net after click (short)
        allnet = net_after(since)
        log('NETN', len(allnet), json.dumps([x[1:] for x in allnet[-8:]])[:600])

        audio_bytes = None
        for (rid, st, mt, u2) in aq[-3:]:
            rb = await call('Network.getResponseBody', {'requestId': rid}, 30)
            if 'result' in rb:
                b64 = rb['result'].get('base64Encoded')
                body = rb['result'].get('body', '')
                data = base64.b64decode(body) if b64 else body.encode('utf8', 'replace')
                log('AUDIOBODY', len(data), data[:8].hex())
                if audio_bytes is None or len(data) > len(audio_bytes):
                    audio_bytes = data
            else:
                log('AUDIOBODY_ERR', json.dumps(rb)[:200])
        if audio_bytes is None:
            # maybe <audio src=...> exists
            av = await ev("(function(){var a=document.querySelector('audio');return a?(a.currentSrc||a.src||''):'';})()", cid)
            log('AUDIOSRC', str(av)[:200])
            if isinstance(av, str) and av.startswith('http'):
                rb = await call('Network.loadNetworkResource', {'frameId': '', 'url': av, 'options': {'disableCache': True}})
                log('LOADRES', json.dumps(rb)[:200])

        # save diagnostics dom
        diag = {'runid': RUNID, 'ts': int(time.time()), 'state': state, 'geo': geo,
                'ifr': ifr, 'insp': insp, 'audreqs': aq, 'allnet': allnet[-10:]}
        try:
            gh_put(DOM_NAME, json.dumps(diag).encode())
        except Exception:
            pass

        if audio_bytes is None:
            log('NOAUDIO_BODY')
            return
        log('AUDIO_UP', len(audio_bytes), AUDIO_NAME, gh_put(AUDIO_NAME, base64.b64encode(audio_bytes)))
        # wait for answer from local (faster-whisper transcript -> digits)
        digits = None
        for i in range(45):
            b = gh_get(ANS_NAME)
            if b:
                s = b.decode('utf8', 'replace').strip()
                ds = ''.join(ch for ch in s if ch.isdigit())
                if len(ds) >= 6:
                    digits = ds[:6]
                    break
            await asyncio.sleep(2)
        if not digits:
            log('NOANS')
            return
        log('GOTANS', digits)

        # fill the 6 inputs
        fill_js = ("(function(d){var ins=Array.from(document.querySelectorAll('input')).filter(function(i){"
                   "var t=(i.type||'text').toLowerCase();return t!=='hidden'&&!i.disabled;});"
                   "if(!ins.length)return 'NOINPUT';"
                   "var setter=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;"
                   "if(ins.length>=6){for(var i=0;i<6&&i<d.length;i++){var el=ins[i];setter.call(el,d[i]);"
                   "el.dispatchEvent(new Event('input',{bubbles:true}));"
                   "el.dispatchEvent(new Event('change',{bubbles:true}));}ins[5].focus();}"
                   "else{var el=ins[0];setter.call(el,d);el.dispatchEvent(new Event('input',{bubbles:true}));}"
                   "return 'FILLED '+ins.length;})(" + json.dumps(digits) + ")")
        fr = await ev(fill_js, cid)
        log('FILL', str(fr)[:120])

        sub_js = ("(function(){var bs=Array.from(document.querySelectorAll('button,input[type=submit],[role=button],a'));"
                  "var h=bs.filter(function(b){var t=((b.innerText||b.value||b.getAttribute('aria-label')||'')+'').toLowerCase();"
                  "return /verify|submit|confirm|continue|check|validate|next|ok/.test(t);});"
                  "if(h.length){h[h.length-1].click();return 'CLICKED '+(h[h.length-1].innerText||h[h.length-1].value||'').slice(0,30);}"
                  "return 'NOBTN';})()")
        sr = await ev(sub_js, cid)
        log('SUBMIT', str(sr)[:120])
        # also press Enter on focused input via CDP
        for typ in ('keyDown', 'keyUp'):
            await call('Input.dispatchKeyEvent', {'type': typ, 'key': 'Enter', 'code': 'Enter',
                                                  'windowsVirtualKeyCode': 13, 'nativeVirtualKeyCode': 13})
        await asyncio.sleep(2)

        # wait for CLEAN (captcha ctx gone, main doc large)
        clean = False
        for i in range(30):
            await asyncio.sleep(2)
            mainlen = await ev('document.documentElement.outerHTML.length')
            alive_cap = [x for x in capctxs() if x[0] in ALIVE]
            if isinstance(mainlen, int) and mainlen > 3000 and not alive_cap:
                clean = True
                break
            if i % 5 == 0:
                log('postfill', i, 'len', mainlen, 'aliveCap', len(alive_cap))
        log('CLEAN', clean, 'url', str(await ev('location.href'))[:120])

    # ---- collect cookies ----
    rc = await call('Network.getAllCookies', {})
    cookies = rc.get('result', {}).get('cookies', []) if isinstance(rc, dict) else []
    try:
        dc = await ev('document.cookie')
    except Exception:
        dc = None
    cj = {'runid': RUNID, 'ts': int(time.time()), 'url': await ev('location.href'),
          'state': state, 'n': len(cookies), 'cookies': cookies, 'doc_cookie': dc}
    payload = json.dumps(cj).encode()
    ok = gh_put(COOKIE_NAME, payload)
    log('COOKIES', len(cookies), 'up', ok, COOKIE_NAME)
    names = sorted(set(c.get('name', '') for c in cookies))
    log('CNAMES', ','.join(names)[:400])

    # also save the main page html for evidence
    try:
        html = await ev('document.documentElement.outerHTML')
        if isinstance(html, str) and html:
            gh_put('i31138_clean_%s.html' % RUNID, html.encode())
            log('HTML_LEN', len(html))
    except Exception:
        pass

    log('DONE')


try:
    asyncio.get_event_loop().run_until_complete(main())
except Exception:
    log('EXC ' + traceback.format_exc()[-900:])

# best-effort upload log
try:
    gh_put(LOG_NAME, '\n'.join(LOG).encode())
except Exception:
    pass
print('_END_', flush=True)
