import socket, re, time, sys
from concurrent.futures import ThreadPoolExecutor

IPS = ['10.32.193.117', '10.32.169.36', '10.32.245.7']
DEFAULT_HINT = b'thirdparty internal service'

def raw_http(ip, port, req, timeout=4.0, maxb=6000):
    try:
        s = socket.create_connection((ip, port), timeout)
        s.settimeout(timeout)
        s.sendall(req)
        d = b''
        while len(d) < maxb:
            try:
                c = s.recv(8192)
            except socket.timeout:
                break
            if not c:
                break
            d += c
        s.close()
        return d
    except Exception as e:
        return b'ERR ' + repr(e).encode()[:120]

def geth(ip, host, path='/', method='GET', extra='', timeout=4.0):
    req = ('%s %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\nConnection: close\r\n%s\r\n'
           % (method, path, host, extra)).encode()
    return raw_http(ip, 80, req, timeout)

def code_of(d):
    if d.startswith(b'ERR'):
        return d.decode('latin1')[:100]
    m = re.match(rb'HTTP/\S+\s+(\d+)', d)
    return m.group(1).decode() if m else '??'

def body_of(d):
    return d.split(b'\r\n\r\n', 1)[-1]

def brief(d):
    b = body_of(d)
    if DEFAULT_HINT in b:
        return 'DEFAULT404'
    return '%s len=%d %r' % (code_of(d), len(b), b[:120])

print('HOST', socket.gethostname())

# 1) port scan
ports = [22, 80, 443, 3000, 4222, 7233, 7234, 8080, 8081, 8233, 8443, 9000, 9090, 9091, 16686, 4317, 4318, 5432, 6379, 8888]
def porttest(a):
    ip, p = a
    try:
        s = socket.socket(); s.settimeout(1.5); r = s.connect_ex((ip, p)); s.close()
        return (ip, p, r)
    except Exception:
        return (ip, p, -1)
op = {}
with ThreadPoolExecutor(max_workers=64) as ex:
    for ip, p, r in ex.map(porttest, [(ip, p) for ip in IPS for p in ports]):
        if r == 0:
            op.setdefault(ip, []).append(p)
print('PORTS', op)

# 2) full response for default host + default IP-host
d = geth('10.32.193.117', 'x', '/')
print('RAW_X_LEN', len(d))
print('RAW_X', repr(d[:600]))

d2 = geth('10.32.193.117', '10.32.193.117', '/')
print('HOST_IP', brief(d2))

# 3) methods on /
for m in ['OPTIONS', 'HEAD', 'POST', 'TRACE', 'PUT']:
    d = geth('10.32.193.117', 'x', '/', method=m)
    print('METHOD', m, brief(d))

# 4) path probes with default host
paths = ['/health', '/healthz', '/healthcheck', '/ready', '/readyz', '/live', '/livez', '/status', '/version',
         '/info', '/metrics', '/debug', '/debug/pprof/', '/actuator', '/actuator/health', '/actuator/env',
         '/actuator/info', '/actuator/configprops', '/actuator/beans', '/actuator/mappings', '/actuator/metrics',
         '/swagger', '/swagger-ui', '/swagger-ui.html', '/swagger-ui/index.html', '/v3/api-docs', '/v2/api-docs',
         '/api-docs', '/openapi.json', '/docs', '/robots.txt', '/favicon.ico', '/.env', '/.git/config',
         '/server-status', '/nginx_status', '/api', '/api/', '/api/v1', '/api/v1/', '/api/v2', '/api/v3',
         '/v1', '/v2', '/v3', '/thirdparty', '/thirdparty/', '/thirdparty/health', '/thirdparty/api',
         '/thirdparty/v1', '/internal', '/internal/health', '/merchant', '/merchants', '/credit', '/credits',
         '/voucher', '/vouchers', '/ecode', '/ecodes', '/order', '/orders', '/supplier', '/suppliers',
         '/credential', '/credentials', '/config', '/configs', '/env', '/debug/vars', '/admin', '/console',
         '/puppeteer', '/nats', '/temporal', '/pgadmin', '/pgread', '/pgwrite', '/otel', '/otelcollector',
         '/snapshot', '/sync', '/partner', '/app', '/live', '/manage', '/wim', '/whoami', '/thumbor',
         '/rg-internal', '/rg', '/api/health', '/api/status', '/api/version']
hits = []
for p in paths:
    d = geth('10.32.193.117', 'x', p)
    if DEFAULT_HINT not in body_of(d):
        hits.append((p, brief(d)))
print('PATH_HITS', len(hits))
for p, b in hits[:40]:
    print('  P', p, b)
print('DONE')
