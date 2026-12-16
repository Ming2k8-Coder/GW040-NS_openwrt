#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Probe GPON and procfs interfaces on a live VNPT iGate GW040-NS over SSH."""

import argparse
import os
import shutil
import stat
import subprocess
import sys
import tempfile

COMMANDS = [
    "/userfs/bin/ponmgr gpon 2>&1",
    "/userfs/bin/ponmgr gpon help 2>&1",
    "/userfs/bin/xponblapicmd 2>&1",
    "cat /proc/pon* 2>/dev/null",
    "cat /proc/gpon* 2>/dev/null",
    "cat /proc/tc3162/* 2>/dev/null",
]


def make_askpass(password: str) -> str:
    is_win = os.name == "nt"
    suffix = ".bat" if is_win else ".sh"
    fd, path = tempfile.mkstemp(prefix="gw040ns_askpass_", suffix=suffix)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        if is_win:
            fh.write(f"@echo {password}\n")
        else:
            fh.write(f"#!/bin/sh\nprintf '%s\\n' '{password.replace(chr(39), chr(39) + chr(92) + chr(39) + chr(39))}'\n")
    if not is_win:
        os.chmod(path, stat.S_IRUSR | stat.S_IXUSR)
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="192.168.1.1", help="Target router IP/hostname")
    parser.add_argument("--user", default="admin", help="SSH username")
    parser.add_argument(
        "--password",
        default=os.environ.get("GW040NS_PASSWORD", "VnT3ch@dm1n"),
        help="SSH password (or set GW040NS_PASSWORD)",
    )
    parser.add_argument("--timeout", type=int, default=8, help="Per-command timeout in seconds")
    args = parser.parse_args()

    ssh_bin = shutil.which("ssh") or ("ssh.exe" if os.name == "nt" else "ssh")
    askpass_path = make_askpass(args.password)
    env = os.environ.copy()
    env["SSH_ASKPASS"] = askpass_path
    env["SSH_ASKPASS_REQUIRE"] = "force"

    try:
        for remote_cmd in COMMANDS:
            print(f"=== CMD: {remote_cmd} ===")
            cmd = [
                ssh_bin,
                "-o", "StrictHostKeyChecking=no",
                "-o", "HostKeyAlgorithms=+ssh-rsa",
                f"{args.user}@{args.host}",
                remote_cmd,
            ]
            res = subprocess.run(
                cmd,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=args.timeout,
                check=False,
            )
            print(res.stdout.decode("latin1", errors="replace"))
    finally:
        if os.path.exists(askpass_path):
            os.remove(askpass_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
