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

grp='API-Gateway-Execution-Logs_g8lbzayo40/production'
arn='arn:aws:logs:eu-west-1:211125548742:log-group:'+grp
now=int(time.time()*1000)
tests=[
 ('q1', {'logGroupNames':[grp],'startTime':now-86400000*7,'endTime':now,'query':'fields @timestamp'}),
 ('q2', {'logGroupNames':[grp],'startTime':now-86400000*7,'endTime':now,'query':'fields @timestamp | limit 1','limit':1}),
 ('q3', {'logGroupNames':[grp],'startTime':now-86400000*7,'endTime':now,'queryString':'fields @timestamp'}),
 ('q4', {'logGroupNames':[grp],'startTime':now-86400000*7,'endTime':now,'query':'fields @timestamp','queryString':'fields @timestamp'}),
 ('q5', {'logGroupIdentifiers':[arn],'startTime':now-86400000*7,'endTime':now,'query':'fields @timestamp'}),
 ('q6', {'logGroupName':grp,'startTime':now-86400000*7,'endTime':now,'query':'fields @timestamp'}),
]
for nm,body in tests:
    st,data=jc('logs','eu-west-1','Logs_20140328.StartQuery', body)
    print('|SQ',nm,st,data[:220].decode('utf8','replace').replace('\n',' '))
    if st==200:
        try:
            qid=json.loads(data).get('queryId')
            time.sleep(2)
            st2,d2=jc('logs','eu-west-1','Logs_20140328.GetQueryResults',{'queryId':qid})
            print('|GQR',nm,st2,d2[:500].decode('utf8','replace').replace('\n',' '))
        except Exception as e: print('|GQRE',e)

st,data=jc('logs','eu-west-1','Logs_20140328.DescribeQueries', {'logGroupName':grp})
print('|DQ',st,data[:200].decode('utf8','replace'))
st,data=jc('logs','eu-west-1','Logs_20140328.GetQueryResults', {'queryId':'abc123'})
print('|GQRfake',st,data[:200].decode('utf8','replace'))
st,data=jc('logs','eu-west-1','Logs_20140328.GetLogGroupFields', {'logGroupName':grp})
print('|LGFields',st,data[:200].decode('utf8','replace'))
# cloudtrail lookup
st,data=call('cloudtrail','eu-west-1','POST','https://cloudtrail.eu-west-1.amazonaws.com/', 'Action=LookupEvents&Version=2013-11-01&MaxResults=5', {'content-type':'application/x-www-form-urlencoded'})
print('|CTLE',st,data[:300].decode('utf8','replace').replace('\n',' '))
print('|END')
