#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Query GPON optical parameters, GEM/T-CONT tables, and logs over Telnet."""

import argparse
import os
import re
import socket
import sys
import time

COMMANDS = [
    "/userfs/bin/ponmgr gpon get onlineDuration",
    "/userfs/bin/ponmgr gpon get phyTransParams",
    "/userfs/bin/ponmgr gpon get GemCnt",
    "/userfs/bin/ponmgr gpon get TcontCnt",
    "/userfs/bin/ponmgr gpon get gemport",
    "/userfs/bin/ponmgr gpon get tcont",
    "/userfs/bin/ponmgr gpon get key_info",
    "/userfs/bin/ponmgr gpon get fecCnt",
    "cat /var/log/messages | grep -i -E 'onu|gpon|omci|alloc' | head -n 30",
]


def run_commands(host: str, port: int, user: str, password: str, commands: list[str], timeout: float) -> dict[str, str]:
    with socket.create_connection((host, port), timeout=timeout) as sock:
        sock.settimeout(timeout)

        def read_until_prompt() -> str:
            buf = b""
            while True:
                try:
                    chunk = sock.recv(1024)
                    if not chunk:
                        break
                    buf += chunk
                    if re.search(rb"[#$]\s*$", buf):
                        break
                except socket.timeout:
                    break
            return buf.decode("latin1", errors="ignore")

        time.sleep(0.5)
        sock.recv(1024)
        sock.sendall((user + "\n").encode("ascii"))
        time.sleep(0.5)
        sock.recv(1024)
        sock.sendall((password + "\n").encode("ascii"))
        time.sleep(0.5)
        read_until_prompt()

        results = {}
        for cmd in commands:
            sock.sendall((cmd + "\n").encode("ascii"))
            results[cmd] = read_until_prompt()
        sock.sendall(b"exit\n")
        return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="192.168.1.1", help="Target router IP/hostname")
    parser.add_argument("--port", type=int, default=23, help="Telnet port")
    parser.add_argument("--user", default="admin", help="Telnet username")
    parser.add_argument(
        "--password",
        default=os.environ.get("GW040NS_PASSWORD", "VnT3ch@dm1n"),
        help="Telnet password (or set GW040NS_PASSWORD)",
    )
    parser.add_argument("--timeout", type=float, default=6.0, help="Socket timeout in seconds")
    args = parser.parse_args()

    res = run_commands(args.host, args.port, args.user, args.password, COMMANDS, args.timeout)
    for cmd, out in res.items():
        print(f"=== {cmd} ===")
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
