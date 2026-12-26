import json, urllib.request, urllib.error, hashlib, hmac, datetime, time, urllib.parse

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
def _h(k,m): return hmac.new(k, m.encode(), hashlib.sha256).digest()
def call(service, region, method, url, body=b'', extra=None, timeout=30):
    if isinstance(body,str): body=body.encode()
    p=urllib.parse.urlsplit(url); host=p.netloc
    query=urllib.parse.urlencode(sorted(urllib.parse.parse_qsl(p.query, keep_blank_values=True)))
    uri=urllib.parse.quote(p.path or '/', safe='/-_.~')
    now=datetime.datetime.utcnow()
    amzdate=now.strftime('%Y%m%dT%H%M%SZ'); date=now.strftime('%Y%m%d')
    hdrs={'host':host,'x-amz-date':amzdate,'x-amz-security-token':TOK}
    if service!='s3': hdrs['content-type']='application/x-www-form-urlencoded; charset=utf-8'
    if extra:
        for k,v in extra.items(): hdrs[k.lower()]=v
    signed=';'.join(sorted(hdrs))
    canon_headers=''.join('%s:%s\n'%(k,hdrs[k].strip()) for k in sorted(hdrs))
    canon='\n'.join([method,uri,query,canon_headers,signed,hashlib.sha256(body).hexdigest()])
    scope='%s/%s/%s/aws4_request'%(date,region,service)
    sts='\n'.join(['AWS4-HMAC-SHA256',amzdate,scope,hashlib.sha256(canon.encode()).hexdigest()])
    k=_h(('AWS4'+SK).encode(),date); k=_h(k,region); k=_h(k,service); k=_h(k,'aws4_request')
    sig=hmac.new(k,sts.encode(),hashlib.sha256).hexdigest()
    auth='AWS4-HMAC-SHA256 Credential=%s/%s, SignedHeaders=%s, Signature=%s'%(AK,scope,signed,sig)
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

def jc(service, region, target, body, ct='application/x-amz-json-1.1'):
    return call(service, region, 'POST', 'https://%s.%s.amazonaws.com/'%(service,region), json.dumps(body), {'content-type':ct,'x-amz-target':target})

st,data=jc('secretsmanager','us-west-2','secretsmanager.ListSecrets', {'MaxResults':100})
print('|RERR', st, data[:250].decode('utf8','replace').replace('\n',' '))

allnames={}
for reg in ['eu-west-1','eu-central-1']:
    names=[]; tok=None
    for _ in range(5):
        body={'MaxResults':100}
        if tok: body['NextToken']=tok
        st,data=jc('secretsmanager',reg,'secretsmanager.ListSecrets',body)
        try:
            js=json.loads(data); names += [s['Name'] for s in js.get('SecretList',[])]; tok=js.get('NextToken')
        except Exception: print('|ERR',reg,st,data[:100]); break
        if not tok: break
    allnames[reg]=names
    print('|NAMES',reg,len(names))
    print(';'.join(names))
    time.sleep(0.3)

# sample GetSecretValue
for nm in ['database/main','database/replica','deployments/config','api_gateway/rg/load_balancer_uri','elasticsearch/password','jg/temp','branch/app_key','default_keypair','piper/eligibility','external/fitbit-engage']:
    reg='eu-west-1' if nm in allnames['eu-west-1'] else 'eu-central-1'
    st,data=jc('secretsmanager',reg,'secretsmanager.GetSecretValue',{'SecretId':nm})
    print('|GSV',nm,st,len(data),data[:160].decode('utf8','replace').replace('\n',' '))

# StartQuery retry
grp='API-Gateway-Execution-Logs_g8lbzayo40/production'
now=int(time.time()*1000)
st,data=jc('logs','eu-west-1','Logs_20140328.StartQuery', {'logGroupNames':[grp],'startTime':now-86400000*30,'endTime':now,'query':'fields @timestamp | limit 1'})
print('|SQ1',st,data[:200].decode('utf8','replace'))
st,data=jc('logs','eu-west-1','Logs_20140328.StartQuery', {'logGroupName':grp,'startTime':now-86400000*30,'endTime':now,'query':'fields @timestamp | limit 1'})
print('|SQ2',st,data[:200].decode('utf8','replace'))
print('|END')
