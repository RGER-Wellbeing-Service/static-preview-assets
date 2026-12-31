import subprocess, sys, time, os, re, threading

SCHEME = sys.argv[1] if len(sys.argv) > 1 else 'https'
HOSTS = sys.argv[2].split(',') if len(sys.argv) > 2 else []
TMO = float(sys.argv[3]) if len(sys.argv) > 3 else 10.0
PORT = sys.argv[4].strip() if len(sys.argv) > 4 else ''
if PORT in ('', '-'):
    PORT = ''
MAXPAR = int(sys.argv[5]) if len(sys.argv) > 5 else 7
T0 = time.time()
os.makedirs('/tmp/t37736', exist_ok=True)
lock = threading.Semaphore(MAXPAR)
out = []

def one(i, h):
    url = '%s://%s%s/' % (SCHEME, h, (':' + PORT) if PORT else '')
    prof = '/tmp/t37736/prof_%d_%d' % (os.getpid(), i)
    with lock:
        t = time.time()
        try:
            r = subprocess.run(['/usr/bin/chromium', '--headless', '--no-sandbox', '--disable-dev-shm-usage',
                                '--disable-gpu', '--ignore-certificate-errors', '--disable-extensions',
                                '--user-data-dir=' + prof, '--dump-dom', url],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=TMO)
            rc = r.returncode
            dom = r.stdout or b''
            err = (r.stderr or b'').decode('utf8', 'replace')
        except subprocess.TimeoutExpired as e:
            rc = 124
            dom = e.stdout or b''
            err = (e.stderr or b'').decode('utf8', 'replace') if isinstance(e.stderr, bytes) else ''
        except Exception as e:
            rc = -1
            dom = b''
            err = repr(e)
        dt = time.time() - t
    txt = dom.decode('utf8', 'replace')
    mt = re.search(r'<title[^>]*>([^<]*)', txt, re.I)
    title = (mt.group(1).strip() if mt else '').replace('\n', ' ')[:50]
    snip = re.sub(r'\s+', ' ', txt[:300]).strip()[:110]
    errl = ''
    for ln in err.splitlines():
        ll = ln.lower()
        if 'gpu_init' in ll or 'passthrough is not supported' in ll:
            continue
        if 'err_' in ll or 'ssl' in ll or 'handshake' in ll or 'timed out' in ll or 'refused' in ll:
            errl = ln.strip()[:120]
            break
    if not errl and err.strip():
        errl = err.strip().splitlines()[-1][:120]
    out.append('C|%s|rc=%d|%.1fs|dl=%d|t=%s|s=%s|e=%s' % (url, rc, dt, len(dom), title, snip, errl))
    try:
        subprocess.run(['rm', '-rf', prof], timeout=5)
    except Exception:
        pass

ths = [threading.Thread(target=one, args=(i, h)) for i, h in enumerate(HOSTS)]
for t in ths:
    t.start()
for t in ths:
    t.join()
for l in out:
    print(l, flush=True)
print('DONE|%d hosts|%.1fs' % (len(HOSTS), time.time() - T0), flush=True)