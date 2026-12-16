#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
import os, re

base = str(REPO_ROOT / 'extracted/rootfs')
targets = [
    'lib/modules/xpon.ko',
    'lib/modules/phy.ko',
    'lib/modules/xpon_int.ko',
    'lib/modules/xponmap.ko',
    'lib/modules/gpon_flow.ko',
    'lib/modules/ponvlan.ko',
    'lib/modules/fe_core.ko',
    'lib/modules/mt7916_ap.ko',
    'userfs/bin/omci',
    'userfs/bin/ponmgr',
]
for t in targets:
    p = os.path.join(base, t)
    d = open(p, 'rb').read()
    has_symtab = b'.symtab' in d
    has_strtab = b'.strtab' in d
    funcs = [s.decode('ascii', 'ignore') for s in re.findall(rb'(?:xpon|gpon|omci|pon|ecnt|fe)_[a-zA-Z0-9_]{3,}', d)]
    uniq = list(dict.fromkeys(funcs))
    is_elf = d[:4] == b"\x7fELF"
    print(f"{t}: size={len(d)} ELF={is_elf} symtab={has_symtab} strtab={has_strtab} syms={len(uniq)} sample={uniq[:5]}")
