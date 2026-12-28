import json, urllib.request
M = 'http://169.254.169.254'
tok = urllib.request.urlopen(urllib.request.Request(M + '/latest/api/token', method='PUT',
        headers={'X-aws-ec2-metadata-token-ttl-seconds': '300'}), timeout=5).read().decode()
def g(p):
    r = urllib.request.Request(M + p)
    r.add_header('X-aws-ec2-metadata-token', tok)
    return urllib.request.urlopen(r, timeout=5).read().decode()
role = g('/latest/meta-data/iam/security-credentials/').strip()
j = json.loads(g('/latest/meta-data/iam/security-credentials/' + role))
print(json.dumps({'role': role, 'AK': j['AccessKeyId'], 'SK': j['SecretAccessKey'], 'T': j['Token'], 'E': j['Expiration']}))
