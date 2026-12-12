import os, re

base = r'D:\Projects\GW040-NS_openwrt\extracted\rootfs'
targets = [
    r'lib\modules\xpon.ko',
    r'lib\modules\phy.ko',
    r'lib\modules\xpon_int.ko',
    r'lib\modules\xponmap.ko',
    r'lib\modules\gpon_flow.ko',
    r'lib\modules\ponvlan.ko',
    r'lib\modules\fe_core.ko',
    r'lib\modules\mt7916_ap.ko',
    r'userfs\bin\omci',
    r'userfs\bin\ponmgr',
]
for t in targets:
    p = os.path.join(base, t)
    d = open(p, 'rb').read()
    has_symtab = b'.symtab' in d
    has_strtab = b'.strtab' in d
    funcs = [s.decode('ascii', 'ignore') for s in re.findall(rb'(?:xpon|gpon|omci|pon|ecnt|fe)_[a-zA-Z0-9_]{3,}', d)]
    uniq = list(dict.fromkeys(funcs))
    print(f'{t}: size={len(d)} ELF={d[:4]==b"\x7fELF"} symtab={has_symtab} strtab={has_strtab} syms={len(uniq)} sample={uniq[:5]}')
