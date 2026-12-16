#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
import os, struct

# 1. Check mtd11_reservearea.bin for non-FF regions and MediaTek EEPROM signatures
res_path = str(REPO_ROOT / 'dump/mtd11_reservearea.bin')
with open(res_path, 'rb') as f:
    res = f.read()

print(f'[mtd11_reservearea] size={len(res)} (0x{len(res):x})')
# Scan in 4KB blocks for non-0xFF data
non_ff = []
for off in range(0, len(res), 0x1000):
    blk = res[off:off+0x1000]
    if any(b != 0xff for b in blk):
        non_ff.append((off, blk[:16].hex()))

print(f'  Non-0xFF 4KB blocks: {len(non_ff)}')
for off, hdr in non_ff[:20]:
    print(f'    0x{off:06x}: {hdr}')

# 2. Check ctromfile.cfg for Wi-Fi / Chip / Board clues
cfg_path = str(REPO_ROOT / 'extracted/romfile/ctromfile.cfg')
with open(cfg_path, 'rb') as f:
    cfg = f.read().decode('latin1', errors='replace')
for kw in ['WLan', 'MT7', '7615', '7603', '7915', '7523', 'GW040', 'Product']:
    idx = cfg.find(kw)
    if idx != -1:
        snippet = cfg[max(0, idx-30):idx+100].replace('\n', ' ').replace('\r', '')
        print(f'[ctromfile {kw}]: {snippet}')
