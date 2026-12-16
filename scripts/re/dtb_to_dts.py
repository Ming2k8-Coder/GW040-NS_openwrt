#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
import os, struct

dtb_path = str(REPO_ROOT / 'extracted/fit/_images_fdt@1.bin')
out_dts = str(REPO_ROOT / 'docs/stock-gw040ns.dts')

with open(dtb_path, 'rb') as f:
    data = f.read()

magic, totalsize, off_struct, off_strings, off_rsv, ver, last_ver, boot_cpu, sz_strings, sz_struct = struct.unpack('>10I', data[:40])
assert magic == 0xd00dfeed, f'Bad magic 0x{magic:08x}'

def get_str(off):
    s = off_strings + off
    e = data.find(b'\x00', s)
    return data[s:e].decode('latin1', errors='replace')

def fmt_val(pval):
    if len(pval) == 0:
        return ''
    # Check if printable string list
    if pval[-1] == 0 and all(32 <= b < 127 or b == 0 for b in pval):
        parts = [p.decode('ascii') for p in pval[:-1].split(b'\x00')]
        if all(len(p) > 0 for p in parts):
            return ' = ' + ', '.join(f'"{p}"' for p in parts)
    if len(pval) % 4 == 0:
        words = struct.unpack(f'>{len(pval)//4}I', pval)
        return ' = <' + ' '.join(f'0x{w:x}' for w in words) + '>'
    return ' = [' + ' '.join(f'{b:02x}' for b in pval) + ']'

lines = ['/dts-v1/;', '']
pos = off_struct
end = pos + sz_struct
depth = 0

while pos < end:
    token = struct.unpack('>I', data[pos:pos+4])[0]
    pos += 4
    if token == 1: # FDT_BEGIN_NODE
        nul = data.find(b'\x00', pos)
        name = data[pos:nul].decode('latin1', errors='replace') or '/'
        pos = (nul + 4) & ~3
        lines.append('\t' * depth + f'{name} {{')
        depth += 1
    elif token == 2: # FDT_END_NODE
        depth -= 1
        lines.append('\t' * depth + '};')
    elif token == 3: # FDT_PROP
        plen, nameoff = struct.unpack('>II', data[pos:pos+8])
        pos += 8
        pname = get_str(nameoff)
        pval = data[pos:pos+plen]
        pos = (pos + plen + 3) & ~3
        lines.append('\t' * depth + f'{pname}{fmt_val(pval)};')
    elif token == 4:
        pass
    elif token == 9:
        break

with open(out_dts, 'w', encoding='utf-8') as out:
    out.write('\n'.join(lines) + '\n')

print(f'Wrote {len(lines)} lines to {out_dts}')
