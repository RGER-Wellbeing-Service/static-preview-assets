#!/usr/bin/env python3
import socket, concurrent.futures
HOSTS = ['10.32.171.75', '10.32.177.66', '10.32.162.18']
PORTS = [22, 80, 88, 443, 2375, 2376, 2377, 7946, 4789, 8500, 8600, 8300, 8301, 8302, 2379, 2380,
         6443, 10250, 3000, 3001, 8080, 8081, 8088, 8888, 9000, 9001, 9090, 9091, 9200, 5432, 6379, 3306,
         5672, 15672, 11211, 27017, 5000, 5001, 8000, 8001, 8008, 8181, 8443, 10000, 50051, 50052,
         7070, 7001, 7002, 9443, 4433, 8009, 50000, 15000, 9010, 9020, 9050, 10001, 28015, 8082, 8083]
def conn(x):
    ip, p = x
    s = socket.socket(); s.settimeout(0.8)
    try:
        return (ip, p, s.connect_ex((ip, p)) == 0)
    except Exception:
        return (ip, p, False)
    finally:
        s.close()
tasks = [(h, p) for h in HOSTS for p in PORTS]
res = []
with concurrent.futures.ThreadPoolExecutor(max_workers=200) as ex:
    for ip, p, ok in ex.map(conn, tasks):
        if ok: res.append((ip, p))
print('OPEN', sorted(res))
