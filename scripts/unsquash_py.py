import os, struct, lzma

sq_path = r'D:\Projects\GW040-NS_openwrt\extracted\fit\_images_filesystem@1.bin'
out_dir = r'D:\Projects\GW040-NS_openwrt\extracted\rootfs'
os.makedirs(out_dir, exist_ok=True)

with open(sq_path, 'rb') as f:
    data = f.read()

# SquashFS 4.0 superblock (96 bytes)
magic, inodes, mkfs_time, block_size, fragments, comp, block_log, flags, no_ids, s_major, s_minor, root_inode, bytes_used, id_table_start, xattr_id_table_start, inode_table_start, dir_table_start, frag_table_start, export_table_start = struct.unpack('<IIIIIHHHHHHQqqqqqqq', data[:96])

print(f'SquashFS v{s_major}.{s_minor}: inodes={inodes}, block_size={block_size}, comp={comp}, bytes_used={bytes_used}')
print(f'  inode_table=0x{inode_table_start:x}, dir_table=0x{dir_table_start:x}, frag_table=0x{frag_table_start:x}')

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

def read_meta(blocks, block_off, byte_off, length):
    buf = b''
    cur_blk = block_off
    cur_off = byte_off
    sorted_keys = sorted(blocks.keys())
    idx = sorted_keys.index(cur_blk)
    while len(buf) < length:
        b = blocks[sorted_keys[idx]]
        take = min(length - len(buf), len(b) - cur_off)
        buf += b[cur_off:cur_off+take]
        idx += 1
        cur_off = 0
    return buf

# Parse root inode
root_blk = (root_inode >> 16) & 0xffffffff
root_off = root_inode & 0xffff
print(f'Root inode: block=0x{root_blk:x}, off=0x{root_off:x}')

def parse_dir(inode_ref, prefix=''):
    blk_off = (inode_ref >> 16) & 0xffffffff
    byte_off = inode_ref & 0xffff
    hdr = read_meta(inode_blocks, blk_off, byte_off, 16)
    itype = struct.unpack('<H', hdr[:2])[0]
    if itype == 1: # basic dir
        d = read_meta(inode_blocks, blk_off, byte_off, 32)
        start_blk, nlink, file_size, d_off, parent = struct.unpack('<IIHHI', d[16:32])
    elif itype == 8: # extended dir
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
            if any(k in full for k in ['omci', 'pon', 'xpon', '.ko', 'Wireless', 'mt79']):
                print(f'  [{etype}] {full}')
            if etype == 1: # dir
                parse_dir((start_b << 16) | offset, full)

parse_dir(root_inode)
