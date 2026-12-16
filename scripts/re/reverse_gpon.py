#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
import os, lzma, re

out_dir = str(REPO_ROOT / 'extracted/fit')
k_lzma = os.path.join(out_dir, '_images_kernel@1.bin')
k_raw_path = os.path.join(out_dir, 'vmlinux.bin')

# 1. Decompress LZMA kernel
with open(k_lzma, 'rb') as f:
    comp = f.read()

try:
    k_raw = lzma.decompress(comp)
    with open(k_raw_path, 'wb') as out:
        out.write(k_raw)
    print(f'[kernel] LZMA decompressed: {len(comp)} -> {len(k_raw)} bytes')
except Exception as e:
    print(f'[kernel] LZMA error: {e}')
    k_raw = b''

# 2. Extract GPON / XPON / OMCI / PON_PHY strings from kernel
if k_raw:
    strings = re.findall(rb'[ -~]{5,}', k_raw)
    gpon_strs = []
    for s in strings:
        low = s.lower()
        if any(k in low for k in [b'gpon', b'xpon', b'omci', b'ploam', b'pon_phy', b'pon_hsgmii', b'tc3162/gpon', b'gemport', b'tcont']):
            gpon_strs.append(s.decode('ascii', errors='ignore'))
    # Deduplicate preserving order
    seen = set()
    uniq = [x for x in gpon_strs if not (x in seen or seen.add(x))]
    print(f'[kernel] Found {len(uniq)} unique GPON/XPON/OMCI strings')
    with open(str(REPO_ROOT / 'docs/gpon-kernel-strings.txt'), 'w', encoding='utf-8') as out:
        out.write('\n'.join(uniq) + '\n')
    for x in uniq[:45]:
        print(' ', x)

# 3. Inspect ctromfile.cfg for GPON/OMCI/Optical parameters
cfg_path = str(REPO_ROOT / 'extracted/romfile/ctromfile.cfg')
with open(cfg_path, 'r', encoding='latin1', errors='replace') as f:
    cfg_lines = f.readlines()

print(f'\n[ctromfile.cfg] total lines={len(cfg_lines)}')
gpon_cfg = [l.strip() for l in cfg_lines if any(k in l.lower() for k in ['gpon', 'xpon', 'omci', 'ploam', 'sn=', 'vendorid', 'loid', 'slid'])]
print(f'  GPON/OMCI config lines: {len(gpon_cfg)}')
for l in gpon_cfg[:30]:
    print(' ', l[:140])
