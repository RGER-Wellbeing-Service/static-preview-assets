import sys, gzip, base64
idx=int(sys.argv[1]) if len(sys.argv)>1 else 0
raw=open('/tmp/i26553_secrets.json','rb').read()
gz=base64.b64encode(gzip.compress(raw,9,mtime=0)).decode()
CH=4400
s=gz[idx*CH:(idx+1)*CH]
print('%d|%d|%s'%(idx,len(gz),s), end='')
