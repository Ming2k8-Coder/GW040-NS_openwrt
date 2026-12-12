import subprocess
import os

with open('askpass.bat', 'w') as f:
    f.write('@echo VnT3ch@dm1n\n')

env = os.environ.copy()
env['SSH_ASKPASS_REQUIRE'] = 'force'
env['SSH_ASKPASS'] = os.path.abspath('askpass.bat')

def run_ssh(remote_cmd):
    cmd = [
        'ssh.exe',
        '-o', 'StrictHostKeyChecking=no',
        '-o', 'HostKeyAlgorithms=+ssh-rsa',
        'admin@192.168.1.1',
        remote_cmd
    ]
    p = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10)
    return p.stdout.decode('latin1'), p.stderr.decode('latin1')

commands = [
    "/userfs/bin/ponmgr --help",
    "/userfs/bin/ponmgr gpon",
    "/userfs/bin/ponmgr gpon get",
    "/userfs/bin/xponblapicmd",
    "cat /proc/tc3162/gpon_act_status",
    "cat /proc/tc3162/gpon_ploam",
    "cat /proc/tc3162/gpon_gem_counter",
    "tcapi get GPON_Entry",
    "tcapi show GPON",
    "cat /var/log/messages | grep -i -E 'gpon|ploam|onu|alloc' | tail -n 30"
]

for c in commands:
    print(f"=== CMD: {c} ===")
    out, err = run_ssh(c)
    print("STDOUT:\n", out.strip())
    if err.strip():
        print("STDERR:\n", err.strip())

if os.path.exists('askpass.bat'):
    os.remove('askpass.bat')
