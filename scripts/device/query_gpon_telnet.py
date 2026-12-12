import socket, time, re

def run_commands(commands):
    s = socket.socket()
    s.settimeout(6)
    s.connect(('192.168.1.1', 23))

    def read_until_prompt():
        buf = b''
        while True:
            try:
                chunk = s.recv(1024)
                if not chunk: break
                buf += chunk
                if re.search(rb'[#$]\s*$', buf):
                    break
            except socket.timeout:
                break
        return buf.decode('latin1', errors='ignore')

    # Wait for login
    time.sleep(0.5)
    s.recv(1024)
    s.sendall(b'admin\n')
    time.sleep(0.5)
    s.recv(1024)
    s.sendall(b'VnT3ch@dm1n\n')
    time.sleep(0.5)
    read_until_prompt()

    results = {}
    for cmd in commands:
        s.sendall((cmd + '\n').encode())
        out = read_until_prompt()
        results[cmd] = out
    s.sendall(b'exit\n')
    s.close()
    return results

cmds = [
    "/userfs/bin/ponmgr gpon get onlineDuration",
    "/userfs/bin/ponmgr gpon get phyTransParams",
    "/userfs/bin/ponmgr gpon get GemCnt",
    "/userfs/bin/ponmgr gpon get TcontCnt",
    "/userfs/bin/ponmgr gpon get gemport",
    "/userfs/bin/ponmgr gpon get tcont",
    "/userfs/bin/ponmgr gpon get key_info",
    "/userfs/bin/ponmgr gpon get fecCnt",
    "cat /var/log/messages | grep -i -E 'onu|gpon|omci|alloc' | head -n 30"
]

res = run_commands(cmds)
for c, out in res.items():
    print(f"=== {c} ===")
    print(out)
