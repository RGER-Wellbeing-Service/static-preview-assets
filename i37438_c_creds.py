import json, urllib.request, traceback

M = 'http://169.254.169.254'
OUT = {}
try:
    tok = urllib.request.urlopen(urllib.request.Request(
        M + '/latest/api/token', method='PUT',
        headers={'X-aws-ec2-metadata-token-ttl-seconds': '300'}), timeout=5).read().decode()

    def g(p):
        rq = urllib.request.Request(M + p)
        rq.add_header('X-aws-ec2-metadata-token', tok)
        return urllib.request.urlopen(rq, timeout=5).read().decode()

    role = g('/latest/meta-data/iam/security-credentials/').strip()
    j = json.loads(g('/latest/meta-data/iam/security-credentials/' + role))
    OUT = {'role': role, 'AccessKeyId': j['AccessKeyId'], 'SecretAccessKey': j['SecretAccessKey'],
           'Token': j['Token'], 'Expiration': j['Expiration']}
except Exception:
    OUT = {'err': traceback.format_exc()[-500:]}

print('CREDSJSON:' + json.dumps(OUT, separators=(',', ':')))
print('END')