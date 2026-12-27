import os, json, sys, urllib.request

def http(url, method='GET', headers=None, data=None, timeout=8):
    req = urllib.request.Request(url, data=data, method=method)
    for k, v in (headers or {}).items(): req.add_header(k, v)
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        return r.status, r.read()
    except Exception as e:
        return 0, repr(e).encode()

def out(s):
    print(s, flush=True)

out('HOST %s uid %s' % (os.uname().nodename, os.getuid()))
for k in sorted(os.environ):
    if any(x in k.upper() for x in ('ECS', 'AWS', 'TASK', 'ROLE', 'PROXY', 'SERVICE', 'STACK', 'ENV')):
        out('ENV %s=%s' % (k, os.environ[k][:120]))

# IMDSv2
st, tok = http('http://169.254.169.254/latest/api/token', 'PUT', {'X-aws-ec2-metadata-token-ttl-seconds': '120'})
out('IMDS_TOK %s %s' % (st, tok[:20]))
if st == 200:
    t = tok.decode()
    st2, r = http('http://169.254.169.254/latest/meta-data/iam/security-credentials/', headers={'X-aws-ec2-metadata-token': t})
    out('IMDS_ROLES %s %s' % (st2, r[:100]))
    if st2 == 200:
        role = r.decode().strip().split('\n')[0]
        st3, j = http('http://169.254.169.254/latest/meta-data/iam/security-credentials/' + role, headers={'X-aws-ec2-metadata-token': t})
        try:
            d = json.loads(j)
            out('EC2ROLE %s AK=%s exp=%s' % (role, d.get('AccessKeyId', '')[:12], d.get('Expiration')))
        except Exception as e:
            out('EC2ROLE parse err %r %s' % (e, j[:80]))

# ECS metadata endpoints
uri = os.environ.get('ECS_CONTAINER_METADATA_URI_V4') or os.environ.get('ECS_CONTAINER_METADATA_URI')
out('ECSMETA_URI=%s' % uri)
if uri:
    for p in ('', '/task', '/container'):
        stx, b = http(uri + p, timeout=4)
        out('ECSMETA%s %s %s' % (p, stx, b[:400].decode('utf8', 'replace')))
rel = os.environ.get('AWS_CONTAINER_CREDENTIALS_RELATIVE_URI') or os.environ.get('AWS_CONTAINER_CREDENTIALS_FULL_URI')
out('CRED_URI=%s' % rel)
if rel:
    u = ('http://169.254.170.2' + rel) if rel.startswith('/') else rel
    stx, b = http(u, timeout=5)
    try:
        d = json.loads(b); out('TASKROLE st=%s AK=%s exp=%s' % (stx, d.get('AccessKeyId', '')[:12], d.get('Expiration')))
    except Exception:
        out('TASKROLE st=%s %s' % (stx, b[:120]))

# processes
out('PS: ' + '; '.join(sorted(set(p for p in os.popen('ps -eo args').read().split('\n')[1:] if p))[:400]))
out('END')
