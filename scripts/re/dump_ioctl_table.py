#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
import re, os

txt = open(str(REPO_ROOT / 'extracted/decompiled/xpon_ko.c'), encoding='utf-8', errors='ignore').read()

sections = [
    ('PHY', 0xd7, 'phy_cmd_proc'),
    ('EPON', 0xd8, 'epon_cmd_proc'),
    ('GPON', 0xd9, 'gpon_cmd_proc'),
    ('IF', 0xda, 'if_cmd_proc'),
    ('FDET', 0xdb, 'fdet_cmd_proc'),
]

header = [
    '/* SPDX-License-Identifier: GPL-2.0-or-later */',
    '/* Auto-extracted from GW040-NS xpon.ko (EcoNet EN7523) */',
    '#ifndef _ECNT_PON_IOCTL_H_',
    '#define _ECNT_PON_IOCTL_H_',
    '',
    '#include <linux/ioctl.h>',
    '',
]

for label, magic, fn in sections:
    i = txt.find(f'// === {fn} @')
    if i == -1:
        continue
    e = txt.find('\n// ===', i + 10)
    body = txt[i:e if e != -1 else len(txt)]
    # Find all ioctl comparisons like param_1 == 0x4004d957
    pat = re.compile(rf'param_1\s*==\s*(0x[0-9a-fA-F]{{4}}{magic:02x}[0-9a-fA-F]{{2}})')
    cmds = sorted(set(pat.findall(body)), key=lambda x: int(x, 16))
    header.append(f'/* {label} commands (magic 0x{magic:02x}) - {len(cmds)} ioctls */')
    for c in cmds:
        val = int(c, 16)
        nr = val & 0xff
        sz = (val >> 16) & 0x3fff
        direction = (val >> 30) & 0x3
        dir_str = {0: 'NONE', 1: 'IOW', 2: 'IOR', 3: 'IOWR'}.get(direction, 'UNK')
        # Find nearby called function or string for context
        m = re.search(re.escape(c) + r'.{0,260}', body, re.S)
        hint = ''
        if m:
            calls = re.findall(r'\b([a-zA-Z_][a-zA-Z0-9_]{3,})\s*\(', m.group(0))
            calls = [k for k in calls if k not in ('GET_IS_FPGA', 'arm_copy_from_user', 'arm_copy_to_user', 'coproc_movefrom_Domain_Access_Control', 'coproc_moveto_Domain_Access_Control', 'InstructionSynchronizationBarrier', '__memzero', 'printk')]
            if calls:
                hint = f' /* {calls[0]} */'
        header.append(f'#define ECNT_{label}_{dir_str}_0x{nr:02X}_{sz}  0x{val:08x}  /* _{dir_str}(0x{magic:02x}, 0x{nr:02x}, {sz}) */{hint}')
    header.append('')

header.append('#endif /* _ECNT_PON_IOCTL_H_ */')

out_dir = str(REPO_ROOT / 'openwrt-target/include')
os.makedirs(out_dir, exist_ok=True)
out_p = os.path.join(out_dir, 'ecnt_pon_ioctl.h')
with open(out_p, 'w', encoding='utf-8') as f:
    f.write('\n'.join(header) + '\n')

print(f'Wrote {out_p} ({len(header)} lines)')
