import os
for f in ['/tmp/w38710_scan_result.txt','/tmp/w38710_stats.json','/tmp/w38710_scan_state.json']:
    if os.path.exists(f):
        print('===FILE', f, os.path.getsize(f))
        print(open(f,'rb').read().decode('utf8','replace')[:2200])
print('HITS_FILE:', os.path.exists('/tmp/w38710_hits.jsonl') and os.path.getsize('/tmp/w38710_hits.jsonl'))
