import subprocess, time
def sh(c):
    return subprocess.run(c, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.decode('utf8','replace')
def t(): return time.strftime('%H:%M:%S')
print('T0', t())
print('CMD', sh("tr '\\0' ' ' < /proc/300392/cmdline 2>&1")[:300])
print('T1', t(), 'VER', sh('timeout 8 /usr/lib/chromium/chromium --version')[:60])
print('T2', t())
print('DT', sh("ls -la /tmp/t30279/prof_a/DevToolsActivePort 2>&1")[:120])
print('SS', sh("ss -ltn | grep -E '36732|37661'")[:200])
print('T3', t())
