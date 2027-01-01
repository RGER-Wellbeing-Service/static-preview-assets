import urllib.request, re
b = urllib.request.urlopen('http://172.16.1.19:7420/queues', timeout=8).read().decode('utf8','replace')
m = re.search(r'<tr[^>]*>.*?/queues/slacker.*?</tr>', b, re.S)
print(m.group(0)[:1200] if m else 'noform')
print('----')
m2 = re.search(r'<form action="/queues/slacker".*?</form>', b, re.S)
print(m2.group(0)[:800] if m2 else 'noform2')
