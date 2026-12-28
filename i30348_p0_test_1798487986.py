import subprocess,os;print("HELLO48", os.uname()[0], subprocess.run("curl -sS -m 10 -o /dev/null -w %{http_code} https://api.ipify.org",shell=True,stdout=subprocess.PIPE).stdout.decode())
