#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
import re

with open(str(REPO_ROOT / 'extracted/decompiled/xpon_ko.c'), encoding='utf-8', errors='ignore') as f:
    txt = f.read()

# Find ioctl and netdev registration functions
for target in ['xpondrv_init', 'pon_netdev', 'omci_netdev', 'xpon_ioctl', 'gpon_ioctl', 'alloc_netdev']:
    matches = [m.start() for m in re.finditer(re.escape(target), txt)]
    print(f'=== {target} ({len(matches)} hits) ===')
    if matches:
        # Print surrounding function header if any
        pos = matches[0]
        fn_hdr = txt.rfind('// ===', 0, pos)
        end_hdr = txt.find('\n\n// ===', pos)
        if fn_hdr != -1:
            snippet = txt[fn_hdr:min(fn_hdr+1500, end_hdr if end_hdr != -1 else fn_hdr+1500)]
            print(snippet[:900])
