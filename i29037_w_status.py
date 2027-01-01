import os, json, sys
print('WFILES', [(f, os.path.getsize('/tmp/'+f)) for f in sorted(os.listdir('/tmp')) if 'w38710' in f][:12])
try:
    st = json.load(open('/tmp/w38710_scan_state.json'))
    print('WPROG done=%d total=%d rows=%d failed=%d' % (st.get('done',0), len(st.get('pages',[])), st.get('rows',0), len(st.get('failed',[]))))
    print('WHITS', json.dumps(st.get('hits',{}), sort_keys=True))
    print('WHOSTS', json.dumps(sorted(st.get('hosts',{}).items(), key=lambda x:-x[1])[:12]))
    print('WJT', json.dumps(sorted(st.get('hist',{}).items(), key=lambda x:-x[1])[:12]))
except Exception as e:
    print('no wstate', repr(e)[:100])
import subprocess
print('PS', subprocess.run("ps aux | grep -c w38710_scan", shell=True, capture_output=True, text=True).stdout.strip())
if os.path.exists('/tmp/w38710_scan_result.txt'):
    b=open('/tmp/w38710_scan_result.txt','rb').read()
    print('WRESULT len', len(b)); sys.stdout.buffer.write(b[-1000:])
