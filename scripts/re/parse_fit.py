#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
import os, struct

tclinux_path = str(REPO_ROOT / 'dump/mtd4_tclinux.bin')
out_dir = str(REPO_ROOT / 'extracted/fit')
os.makedirs(out_dir, exist_ok=True)

with open(tclinux_path, 'rb') as f:
    data = f.read()

base = 0x100
magic, totalsize, off_struct, off_strings, off_rsv, ver, last_ver, boot_cpu, sz_strings, sz_struct = struct.unpack('>10I', data[base:base+40])
print(f'FIT: magic=0x{magic:08x} totalsize=0x{totalsize:x} off_struct=0x{off_struct:x} off_strings=0x{off_strings:x}')

def get_str(off):
    s = base + off_strings + off
    e = data.find(b'\x00', s)
    return data[s:e].decode('latin1', errors='replace')

pos = base + off_struct
end = pos + sz_struct
depth = 0
path_stack = []

while pos < end:
    token = struct.unpack('>I', data[pos:pos+4])[0]
    pos += 4
    if token == 1: # FDT_BEGIN_NODE
        nul = data.find(b'\x00', pos)
        name = data[pos:nul].decode('latin1', errors='replace')
        pos = (nul + 4) & ~3
        path_stack.append(name or '/')
        print('  ' * depth + f'[{name or "/"}]')
        depth += 1
    elif token == 2: # FDT_END_NODE
        depth -= 1
        if path_stack: path_stack.pop()
    elif token == 3: # FDT_PROP
        plen, nameoff = struct.unpack('>II', data[pos:pos+8])
        pos += 8
        pname = get_str(nameoff)
        pval = data[pos:pos+plen]
        pos = (pos + plen + 3) & ~3
        if pname == 'data' and plen > 64:
            node_name = '_'.join(path_stack).strip('/').replace('/', '_')
            out_p = os.path.join(out_dir, f'{node_name}.bin')
            with open(out_p, 'wb') as out:
                out.write(pval)
            print('  ' * depth + f'{pname}: <{plen} bytes -> {node_name}.bin>')
        elif plen == 4:
            val_u32 = struct.unpack('>I', pval)[0]
            print('  ' * depth + f'{pname}: 0x{val_u32:08x} ({val_u32})')
        else:
            s = pval.rstrip(b'\x00').decode('latin1', errors='replace')
            print('  ' * depth + f'{pname}: {s!r}')
    elif token == 4: # FDT_NOP
        pass
    elif token == 9: # FDT_END
        break
    else:
        print(f'Unknown token {token} at 0x{pos-4:x}')
        break
