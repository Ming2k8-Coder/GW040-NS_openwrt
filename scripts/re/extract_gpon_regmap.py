#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
import os, re, collections

dec_dir = str(REPO_ROOT / 'extracted/decompiled')
out_md = str(REPO_ROOT / 'docs/gpon-register-and-ioctl-map.md')

files = ['phy_ko.c', 'xpon_ko.c', 'xpon_int_ko.c', 'gpon_flow_ko.c', 'xponmap_ko.c', 'ponvlan_ko.c', 'fe_core_ko.c', 'eth_ko.c', 'eth_ephy_ko.c', 'qdma_lan_ko.c', 'qdma_wan_ko.c', 'npu_ko.c', 'ponmacfilter_ko.c', 'xpon_igmp_ko.c', 'ecnthook_ko.c', 'sif_ko.c']

lines = [
    '# GW040-NS GPON/XPON Hardware Register & Hook Map',
    '',
    'Extracted automatically from Ghidra decompiled C pseudocode (`extracted/decompiled/*.c`).',
    ''
]

for fn in files:
    p = os.path.join(dec_dir, fn)
    if not os.path.exists(p): continue
    txt = open(p, encoding='utf-8', errors='ignore').read()
    funcs = re.findall(r'// === (\S+) @', txt)
    # MMIO / kseg1 EcoNet addresses: 0x1fa....., 0x1fb....., 0xbfa....., 0xbfb.....
    regs = sorted(set(re.findall(r'0x(?:1f[ab]|bf[ab])[0-9a-fA-F]{5}', txt)))
    # __ECNT_HOOK(group, id)
    hooks = sorted(set(re.findall(r'__ECNT_HOOK\((0x[0-9a-fA-F]+|\d+)\s*,\s*(0x[0-9a-fA-F]+|\d+)', txt)))
    # /proc/ paths
    procs = sorted(set(re.findall(r'"([^\n"]*(?:proc|tc3162|pon_phy|xpon|gpon)[^\n"]*)"', txt)))
    procs = [p for p in procs if len(p) < 60]

    lines.append(f'## `{fn}` ({len(funcs)} named functions)')
    lines.append('')
    if regs:
        lines.append(f'- **MMIO Registers ({len(regs)} unique):**')
        lines.append('  `' + '`, `'.join(regs[:40]) + ('`' if len(regs) <= 40 else f'`, ... (+{len(regs)-40} more)'))
    if hooks:
        lines.append('- **ECNT Hooks (`__ECNT_HOOK(group, id)`):** ' + ', '.join(f'`({g}, {i})`' for g, i in hooks[:20]))
    if procs:
        lines.append('- **Proc/Debug Entries:** ' + ', '.join(f'`{x}`' for x in procs[:15]))
    lines.append('')

with open(out_md, 'w', encoding='utf-8') as out:
    out.write('\n'.join(lines) + '\n')
print(f'Wrote {out_md}')
