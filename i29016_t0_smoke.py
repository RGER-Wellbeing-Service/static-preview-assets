import socket, subprocess
print('HOST', socket.gethostname())
print('EGRESS', subprocess.run('curl -sS -m 8 https://checkip.amazonaws.com', shell=True, capture_output=True, text=True).stdout.strip())
print('DONE')
