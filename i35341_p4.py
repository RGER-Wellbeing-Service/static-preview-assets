import json, urllib.request, urllib.error, hashlib, hmac, datetime
B='http://169.254.169.254'
def imds(p, tok=None, method='GET', hdr=None, tmo=2.5):
    h={}
    if tok: h['X-aws-ec2-metadata-token']=tok
    if hdr: h.update(hdr)
    return urllib.request.urlopen(urllib.request.Request(B+p, method=method, headers=h), timeout=tmo).read()
tok=None
try: tok=imds('/latest/api/token', method='PUT', hdr={'X-aws-ec2-metadata-token-ttl-seconds':'21600'}).decode()
except Exception as e: print('IMDSV2 ERR', type(e).__name__)
try:
    doc=json.loads(imds('/latest/dynamic/instance-identity/document', tok))
    print('META', doc.get('instanceId'), doc.get('region'), doc.get('privateIp'), doc.get('accountId'))
except Exception as e: print('DOC ERR', str(e)[:60]); raise SystemExit
roles=imds('/latest/meta-data/iam/security-credentials/', tok).decode().strip().split('\n')
print('ROLES', ','.join(roles)[:120])
cr=json.loads(imds('/latest/meta-data/iam/security-credentials/'+roles[0], tok))
print('AK', cr['AccessKeyId'][:10], cr['Expiration'][:16])
region=doc.get('region'); ak=cr['AccessKeyId']; sk=cr['SecretAccessKey']; st=cr['Token']
def sign(service, region, host, body):
    t=datetime.datetime.utcnow(); ad=t.strftime('%Y%m%dT%H%M%SZ'); ds=t.strftime('%Y%m%d')
    ph=hashlib.sha256(body.encode()).hexdigest()
    hdrs={'content-type':'application/x-www-form-urlencoded; charset=utf-8','host':host,'x-amz-date':ad,'x-amz-security-token':st}
    shl=sorted(hdrs); ch=''.join('%s:%s\n'%(k,hdrs[k]) for k in shl); signed=';'.join(shl)
    creq='\n'.join(['POST','/', '', ch, signed, ph])
    scope='%s/%s/%s/aws4_request'%(ds,region,service)
    sts='\n'.join(['AWS4-HMAC-SHA256',ad,scope,hashlib.sha256(creq.encode()).hexdigest()])
    k=('AWS4'+sk).encode()
    for m in (ds,region,service,'aws4_request'): k=hmac.new(k,m.encode(),hashlib.sha256).digest()
    hdrs['Authorization']='AWS4-HMAC-SHA256 Credential=%s/%s, SignedHeaders=%s, Signature=%s'%(ak,scope,signed,hmac.new(k,sts.encode(),hashlib.sha256).hexdigest())
    return hdrs
def ec2(region, action, extra=''):
    host='ec2.%s.amazonaws.com'%region
    body='Action=%s&Version=2016-11-15%s'%(action, extra)
    r=urllib.request.Request('https://%s/'%host, data=body.encode(), headers=sign('ec2',region,host,body), method='POST')
    try: resp=urllib.request.urlopen(r, timeout=10); return resp.status, resp.read().decode('utf-8','replace')
    except urllib.error.HTTPError as e: return e.code, e.read().decode('utf-8','replace')
    except Exception as e: return -1, str(e)
import re
for act in ['DescribeVpcs','DescribeVpcPeeringConnections','DescribeTransitGatewayAttachments']:
    code, txt = ec2(region, act)
    if code==200:
        print('OK', act, 'n=%d'%txt.count('<item>'), ' '.join(re.findall(r'<(vpcId|vpcPeeringConnectionId|transitGatewayAttachmentId|transitGatewayId|status|state|cidrBlock)>([^<]+)<', txt)[:0])or '', re.sub(r'<[^>]+>','|',txt)[:520])
    else:
        err=txt.split('<Message>')[1].split('</Message>')[0] if '<Message>' in txt else txt
        print('ERR', act, code, err[:80])
print('END')
