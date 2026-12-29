import sys, os, subprocess
sys.path.insert(0,'/opt/artex/data/tasks/10/i31554')
import rce, ghi
rce.W='/opt/artex/data/tasks/10/i31554'; rce.RAW=rce.W+'/raw'
os.makedirs(rce.RAW, exist_ok=True)
bs = rce.run(["echo RCEOK; id; hostname; curl -sS -m 8 checkip.amazonaws.com"], 'smoke', outsz=2000, w=16000, h=800)
print('=====OUT====='); print(bs.decode('utf8','replace') if bs else 'NONE')
