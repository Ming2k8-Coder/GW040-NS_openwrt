#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
import re

# 1. Inspect ioctl dispatchers in xpon_ko.c, gpon_flow_ko.c, xponmap_ko.c, ponvlan_ko.c
for fn in ['xpon_ko.c', 'gpon_flow_ko.c', 'xponmap_ko.c', 'ponvlan_ko.c']:
    p = str(REPO_ROOT / f"extracted/decompiled/{fn}")
    txt = open(p, encoding='utf-8', errors='ignore').read()
    funcs = re.findall(r'// === (\S+) @', txt)
    ioctls = [x for x in funcs if 'ioctl' in x.lower() or 'fops' in x.lower()]
    print(f'=== {fn}: ioctl funcs = {ioctls[:10]} ===')
    for target in ioctls[:2]:
        idx = txt.find(f'// === {target} @')
        end = txt.find('\n// ===', idx + 10)
        snippet = txt[idx:end if end != -1 else idx+2000]
        # Print case 0x... lines
        cases = re.findall(r'case\s+0x[0-9a-fA-F]+:', snippet)
        print(f'  {target}: {len(cases)} cases -> {cases[:12]}')

# 2. Check eth_ko.c for portmap / switch port order
eth_txt = open(str(REPO_ROOT / 'extracted/decompiled/eth_ko.c'), encoding='utf-8', errors='ignore').read()
for target in ['macInit', 'eth_portmap', 'port_reverse']:
    for m in re.finditer(r'// === ([^\n]*' + target + r'[^\n]*) @', eth_txt):
        print(f'=== eth_ko.c: {m.group(1)} ===')
        s = m.start()
        print(eth_txt[s:s+600])
