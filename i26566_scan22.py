import asyncio, socket, sys, time, json

async def probe(ip, port, sem, timeout, out, tag):
    async with sem:
        try:
            fut = asyncio.open_connection(ip, port)
            r, w = await asyncio.wait_for(fut, timeout=timeout)
            # grab banner briefly
            try:
                b = await asyncio.wait_for(r.read(80), timeout=0.7)
            except Exception:
                b = b''
            w.close()
            try: await w.wait_closed()
            except Exception: pass
            out.append('%s:%d %s %r' % (ip, port, tag, b[:60]))
        except Exception:
            pass

async def scan_range(prefix, cidr_last_octets, port, timeout, conc, out):
    sem = asyncio.Semaphore(conc)
    tasks = []
    for a in range(0, 256):
        for b in cidr_last_octets:
            ip = '%s.%d.%d' % (prefix, a, b)
            tasks.append(asyncio.create_task(probe(ip, port, sem, timeout, out, 'open')))
            if len(tasks) >= 4096:
                await asyncio.gather(*tasks); tasks = []
    if tasks: await asyncio.gather(*tasks)

async def main():
    out = []
    plan = sys.argv[1] if len(sys.argv) > 1 else 'small'
    t0 = time.time()
    if plan == 'small':
        # local subnets
        await scan_range('172.16.1', range(0, 256), 22, 0.6, 400, out)
        await scan_range('172.18.0', range(0, 256), 22, 0.6, 400, out)
    elif plan == '10_32':
        await scan_range('10.32', range(0, 256), 22, 0.8, 700, out)
    elif plan == '10_31':
        await scan_range('10.31', range(0, 256), 22, 0.8, 700, out)
    elif plan == '10_0_101':
        await scan_range('10.0.101', range(0, 256), 22, 0.8, 400, out)
    with open('/tmp/i26566_scan_%s.txt' % plan, 'w') as f:
        f.write('\n'.join(out) + '\nDONE %.1fs n=%d\n' % (time.time()-t0, len(out)))
    print('\n'.join(out[:80]) + '\nEND n=%d dt=%.1f' % (len(out), time.time()-t0))

if __name__ == '__main__':
    asyncio.run(main())
