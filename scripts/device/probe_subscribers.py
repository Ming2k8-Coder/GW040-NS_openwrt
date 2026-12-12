import subprocess, os

with open('askpass.bat', 'w') as f:
    f.write('@echo VnT3ch@dm1n\n')

env = os.environ.copy()
env['SSH_ASKPASS'] = os.path.abspath('askpass.bat')
env['SSH_ASKPASS_REQUIRE'] = 'force'

cmds = [
    '/userfs/bin/ponmgr gpon 2>&1',
    '/userfs/bin/ponmgr gpon help 2>&1',
    '/userfs/bin/xponblapicmd 2>&1',
    'cat /proc/pon* 2>/dev/null',
    'cat /proc/gpon* 2>/dev/null',
    'cat /proc/tc3162/* 2>/dev/null'
]

for c in cmds:
    print(f'=== CMD: {c} ===')
    cmd = ['ssh.exe', '-o', 'StrictHostKeyChecking=no', '-o', 'HostKeyAlgorithms=+ssh-rsa', 'admin@192.168.1.1', c]
    res = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=8)
    print(res.stdout.decode('latin1'))

if os.path.exists('askpass.bat'): os.remove('askpass.bat')
