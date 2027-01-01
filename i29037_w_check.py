import urllib.request, re, html, json
b = urllib.request.urlopen('http://172.16.1.19:7420/queues', timeout=8).read().decode('utf8','replace')
rows = re.findall(r'<a href="/queues/[^"]+">([^<]+)</a>\s*</td>\s*<td>(\d+)</td>', b)
print('NQ', len(rows), [r[0] for r in rows])
st = json.loads(urllib.request.urlopen('http://172.16.1.19:7420/stats', timeout=8).read().decode())
q = st['faktory']['queues']
print('STATS_Q', len(q), 'slacker' in q, 'slacker_val', q.get('slacker'))
print('SETS', st['faktory']['sets'], 'WORKERS', st['faktory']['tasks'].get('Workers'), 'PROC', st['faktory']['tasks'].get('Busy'))
print('ENQ', st['faktory']['total_enqueued'], 'PROCESSED', st['faktory']['total_processed'], 'FAILED', st['faktory']['total_failures'])
