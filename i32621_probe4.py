import socket, time
from concurrent.futures import ThreadPoolExecutor
IPS = ['10.32.11.93', '10.32.21.69', '10.32.31.219', '10.32.31.228']
PORTS = [21, 22, 25, 53, 80, 81, 443, 445, 465, 587, 636, 993, 995, 1080, 1433, 1521, 1883, 2049, 2375, 2376, 3000,
         3306, 3389, 4222, 4317, 4318, 5000, 5001, 5432, 5672, 6379, 6443, 7000, 8000, 8001, 8080, 8081, 8088, 8123,
         8161, 8200, 8443, 8500, 8888, 9000, 9090, 9092, 9200, 9300, 9411, 9443, 10000, 11211, 27017, 28017, 15672]
def chk(x):
    ip, p = x
    s = socket.socket(); s.settimeout(0.8)
    try:
        if s.connect_ex((ip, p)) == 0: return (ip, p)
    except Exception: pass
    finally: s.close()
    return None
t0 = time.time()
with ThreadPoolExecutor(max_workers=200) as ex:
    for r in ex.map(chk, [(ip, p) for ip in IPS for p in PORTS], chunksize=8):
        if r: print('OPEN', r[0], r[1])
print('SCAN DONE %.1f' % (time.time() - t0))
