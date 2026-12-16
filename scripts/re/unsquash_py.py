#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
import os, struct, lzma

sq_path = str(REPO_ROOT / 'extracted/fit/_images_filesystem@1.bin')
out_dir = str(REPO_ROOT / 'extracted/rootfs')
os.makedirs(out_dir, exist_ok=True)

with open(sq_path, 'rb') as f:
    data = f.read()

magic, inodes, mkfs_time, block_size, fragments, comp, block_log, flags, no_ids, s_major, s_minor, root_inode, bytes_used, id_table_start, xattr_id_table_start, inode_table_start, dir_table_start, frag_table_start, export_table_start = struct.unpack('<IIIIIHHHHHHQqqqqqqq', data[:96])

print(f'SquashFS v{s_major}.{s_minor}: inodes={inodes}, block_size={block_size}, fragments={fragments}, comp={comp}')

def read_metablock(offset):
    hdr = struct.unpack('<H', data[offset:offset+2])[0]
    uncompressed = (hdr & 0x8000) != 0
    size = hdr & 0x7fff
    raw = data[offset+2:offset+2+size]
    if not uncompressed:
        raw = lzma.decompress(raw)
    return raw, offset + 2 + size

def load_table(start, end):
    blocks = {}
    pos = start
    while pos < end:
        rel = pos - start
        blk, next_pos = read_metablock(pos)
        blocks[rel] = blk
        pos = next_pos
    return blocks

inode_blocks = load_table(inode_table_start, dir_table_start)
dir_blocks = load_table(dir_table_start, frag_table_start)

# Load fragment table
frag_entries = []
if fragments > 0 and frag_table_start != -1:
    num_frag_ptrs = (fragments + 511) // 512
    ptrs = struct.unpack(f'<{num_frag_ptrs}Q', data[frag_table_start:frag_table_start + num_frag_ptrs*8])
    for ptr in ptrs:
        blk, _ = read_metablock(ptr)
        for off in range(0, len(blk), 16):
            if len(frag_entries) < fragments:
                f_start, f_size, _ = struct.unpack('<QII', blk[off:off+16])
                frag_entries.append((f_start, f_size))

frag_cache = {}
def get_fragment(idx):
    if idx not in frag_cache:
        f_start, f_size = frag_entries[idx]
        uncomp = (f_size & (1 << 24)) != 0
        sz = f_size & ((1 << 24) - 1)
        raw = data[f_start:f_start+sz]
        frag_cache[idx] = raw if uncomp else lzma.decompress(raw)
    return frag_cache[idx]

def read_meta(blocks, block_off, byte_off, length):
    buf = b''
    cur_off = byte_off
    sorted_keys = sorted(blocks.keys())
    idx = sorted_keys.index(block_off)
    while len(buf) < length:
        b = blocks[sorted_keys[idx]]
        take = min(length - len(buf), len(b) - cur_off)
        buf += b[cur_off:cur_off+take]
        idx += 1
        cur_off = 0
    return buf

def extract_file(inode_ref, rel_path):
    blk_off = (inode_ref >> 16) & 0xffffffff
    byte_off = inode_ref & 0xffff
    hdr = read_meta(inode_blocks, blk_off, byte_off, 16)
    itype = struct.unpack('<H', hdr[:2])[0]
    if itype == 2: # basic file
        meta = read_meta(inode_blocks, blk_off, byte_off, 32)
        blocks_start, frag_idx, frag_off, file_size = struct.unpack('<IIII', meta[16:32])
        hdr_len = 32
    elif itype == 9: # extended file
        meta = read_meta(inode_blocks, blk_off, byte_off, 56)
        blocks_start, file_size, sparse, nlink, frag_idx, frag_off, xattr = struct.unpack('<QQQIIII', meta[16:56])
        hdr_len = 56
    else:
        return None

    has_frag = (frag_idx != 0xffffffff)
    n_blocks = (file_size // block_size) if has_frag else ((file_size + block_size - 1) // block_size)
    full_meta = read_meta(inode_blocks, blk_off, byte_off, hdr_len + n_blocks * 4)
    blk_sizes = struct.unpack(f'<{n_blocks}I', full_meta[hdr_len:]) if n_blocks > 0 else ()

    out_bytes = bytearray()
    pos = blocks_start
    for bs in blk_sizes:
        uncomp = (bs & (1 << 24)) != 0
        sz = bs & ((1 << 24) - 1)
        if sz == 0:
            out_bytes.extend(b'\x00' * block_size)
        else:
            raw = data[pos:pos+sz]
            out_bytes.extend(raw if uncomp else lzma.decompress(raw))
            pos += sz

    if has_frag:
        frag_data = get_fragment(frag_idx)
        rem = file_size - len(out_bytes)
        out_bytes.extend(frag_data[frag_off:frag_off+rem])

    dest = os.path.join(out_dir, rel_path.lstrip('/').replace('/', os.sep))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, 'wb') as out:
        out.write(out_bytes[:file_size])
    return len(out_bytes[:file_size])

WANT_PREFIXES = (
    '/lib/modules/',
    '/userfs/bin/',
    '/userfs/profile.cfg',
    '/userfs/led.conf',
    '/etc/led.conf',
    '/usr/script/',
    '/usr/etc/Wireless/',
    '/lib/libapi_omci',
    '/lib/libpon_',
    '/lib/libxpon',
    '/lib/firmware/mt7916',
)

extracted_count = 0
def parse_dir(inode_ref, prefix=''):
    global extracted_count
    blk_off = (inode_ref >> 16) & 0xffffffff
    byte_off = inode_ref & 0xffff
    hdr = read_meta(inode_blocks, blk_off, byte_off, 16)
    itype = struct.unpack('<H', hdr[:2])[0]
    if itype == 1:
        d = read_meta(inode_blocks, blk_off, byte_off, 32)
        start_blk, nlink, file_size, d_off, parent = struct.unpack('<IIHHI', d[16:32])
    elif itype == 8:
        d = read_meta(inode_blocks, blk_off, byte_off, 40)
        nlink, file_size, start_blk, parent, i_count, d_off, xattr = struct.unpack('<IIIIHHI', d[16:40])
    else:
        return
    if file_size <= 3:
        return
    raw_dir = read_meta(dir_blocks, start_blk, d_off, file_size - 3)
    p = 0
    while p < len(raw_dir):
        count, start_b, inode_num = struct.unpack('<III', raw_dir[p:p+12])
        p += 12
        for _ in range(count + 1):
            offset, inode_off, etype, nsize = struct.unpack('<HhHH', raw_dir[p:p+8])
            p += 8
            name = raw_dir[p:p+nsize+1].decode('latin1', errors='replace')
            p += nsize + 1
            full = f'{prefix}/{name}'
            ref = (start_b << 16) | offset
            if etype == 1:
                parse_dir(ref, full)
            elif etype == 2 and any(full.startswith(pfx) for pfx in WANT_PREFIXES):
                sz = extract_file(ref, full)
                if sz is not None:
                    extracted_count += 1

parse_dir(root_inode)
print(f'Extracted {extracted_count} files to {out_dir}')
