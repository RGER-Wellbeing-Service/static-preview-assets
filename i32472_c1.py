import json, urllib.request, os, time

def req(u, h=None, method='GET', to=5):
    r = urllib.request.Request(u, headers=h or {}, method=method)
    with urllib.request.urlopen(r, timeout=to) as x:
        return x.status, x.read().decode()

out = {}
try:
    _, tok = req('http://169.254.169.254/latest/api/token', {'X-aws-ec2-metadata-token-ttl-seconds': '300'}, 'PUT')
    h = {'X-aws-ec2-metadata-token': tok}
    _, roles = req('http://169.254.169.254/latest/meta-data/iam/security-credentials/', h)
    role = roles.strip().split('\n')[0]
    _, body = req('http://169.254.169.254/latest/meta-data/iam/security-credentials/' + role, h)
    j = json.loads(body)
    out = {'role': role, 'AK': j.get('AccessKeyId'), 'SK': j.get('SecretAccessKey'), 'T': j.get('Token'), 'E': j.get('Expiration')}
    _, iid = req('http://169.254.169.254/latest/meta-data/instance-id', h)
    out['iid'] = iid.strip()
    out['ts'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
except Exception as e:
    out['err'] = repr(e)[:300]
print(json.dumps(out))
