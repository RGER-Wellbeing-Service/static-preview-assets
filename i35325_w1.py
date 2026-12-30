import socket, subprocess
print('HOST', socket.gethostname())
print('ID', subprocess.check_output('id', shell=True).decode().strip()[:80])
print('ADDR', subprocess.check_output('ip -4 addr', shell=True).decode().replace('\n','|')[:500])
print('ROUTE', subprocess.check_output('ip route', shell=True).decode().replace('\n','|')[:400])
print('RESOLV', open('/etc/resolv.conf').read().replace('\n','|')[:250])
print('END')
