#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
import os, gzip, struct

dump_dir = str(REPO_ROOT / 'dump')
out_dir = str(REPO_ROOT / 'extracted')
os.makedirs(out_dir, exist_ok=True)

# 1. Inspect mtd1_romfile.bin (gzip)
with open(os.path.join(dump_dir, 'mtd1_romfile.bin'), 'rb') as f:
    rom_raw = f.read()
try:
    rom_dec = gzip.decompress(rom_raw)
    with open(os.path.join(out_dir, 'romfile_decompressed.bin'), 'wb') as out:
        out.write(rom_dec)
    print(f'[mtd1_romfile] gzip decompressed: {len(rom_dec)} bytes')
    print('  head:', rom_dec[:200].decode('latin1', errors='replace').replace('\n', ' '))
except Exception as e:
    print(f'[mtd1_romfile] gzip error: {e}')

# 2. Inspect mtd2_kernel.bin (HDR2)
with open(os.path.join(dump_dir, 'mtd2_kernel.bin'), 'rb') as f:
    k = f.read()

print(f'\n[mtd2_kernel] size={len(k)}')
print('  HDR2 ascii(16..64):', k[16:64])
# Search for uImage magic (27 05 19 56), FDT magic (d0 0d fe ed), LZMA/XZ (fd 37 7a 58 5a 00), gzip (1f 8b 08)
for name, sig in [
    ('uImage', b'\x27\x05\x19\x56'),
    ('FDT/DTB', b'\xd0\x0d\xfe\xed'),
    ('XZ', b'\xfd7zXZ\x00'),
    ('gzip', b'\x1f\x8b\x08'),
    ('zImage_ARM', b'\x18\x28\x6f\x01'),
]:
    idx = k.find(sig)
    hits = []
    while idx != -1 and len(hits) < 5:
        hits.append(hex(idx))
        idx = k.find(sig, idx + 1)
    print(f'  {name} offsets:', hits)
