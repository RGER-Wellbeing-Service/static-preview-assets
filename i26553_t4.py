import sys, gzip, base64, io
idx=int(sys.argv[1]) if len(sys.argv)>1 else 0
raw=open('/tmp/i26553_secrets.json','rb').read()
buf=io.BytesIO()
with gzip.GzipFile(fileobj=buf, mode='wb', compresslevel=9, mtime=0) as f: f.write(raw)
gz=base64.b64encode(buf.getvalue()).decode()
CH=4400
s=gz[idx*CH:(idx+1)*CH]
print('%d|%d|%s'%(idx,len(gz),s), end='')
