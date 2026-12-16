#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
import os, zlib, struct

dump_dir = str(REPO_ROOT / 'dump')
out_dir = str(REPO_ROOT / 'extracted')
os.makedirs(out_dir, exist_ok=True)

# 1. Decompress mtd1_romfile.bin ignoring trailing 0xFF
with open(os.path.join(dump_dir, 'mtd1_romfile.bin'), 'rb') as f:
    rom_raw = f.read()
d = zlib.decompressobj(16 + zlib.MAX_WBITS)
rom_dec = d.decompress(rom_raw)
with open(os.path.join(out_dir, 'romfile_decompressed.xml'), 'wb') as out:
    out.write(rom_dec)
print(f'[mtd1_romfile] decompressed {len(rom_dec)} bytes (unused tail={len(d.unused_data)} bytes)')
print('  head:', rom_dec[:300].decode('latin1', errors='replace'))

# 2. Parse FDT header at 0x100 in mtd2_kernel.bin
with open(os.path.join(dump_dir, 'mtd2_kernel.bin'), 'rb') as f:
    k = f.read()

fdt_off = 0x100
magic, totalsize, off_dt_struct, off_dt_strings, off_mem_rsvmap, version, last_comp_ver, boot_cpuid, size_dt_strings, size_dt_struct = struct.unpack('>10I', k[fdt_off:fdt_off+40])
print(f'\n[mtd2_kernel FDT @ 0x100] magic=0x{magic:08x} totalsize={totalsize} (0x{totalsize:x}) version={version}')
with open(os.path.join(out_dir, 'kernel_fit_header.dtb'), 'wb') as out:
    out.write(k[fdt_off:fdt_off+totalsize])
print('  Saved kernel_fit_header.dtb')
