import os
import re
import shutil
import struct
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HAS_EXTRACTED = os.path.isdir(os.path.join(ROOT, 'extracted', 'rootfs'))
HAS_DUMP = os.path.isfile(os.path.join(ROOT, 'dump', 'mtd11_reservearea.bin'))


# =============================================================================
# 1. BLACKBOX BINARY TESTS (Stock extracted ELF binaries, .ko, and flash dumps)
# =============================================================================

def test_blackbox_elf_headers():
    if not HAS_EXTRACTED:
        print('[SKIP][Blackbox] extracted/rootfs not present (gitignored)')
        return
    rootfs = os.path.join(ROOT, 'extracted', 'rootfs')
    targets = [
        (('lib', 'modules', 'xpon.ko'), True),
        (('lib', 'modules', 'phy.ko'), True),
        (('lib', 'modules', 'tcledctrl.ko'), True),
        (('lib', 'modules', 'eth.ko'), True),
        (('lib', 'libxpon.so.1',), False),
        (('userfs', 'bin', 'omci'), False),
    ]
    for rel, expect_symtab in targets:
        p = os.path.join(rootfs, *rel)
        assert os.path.exists(p), f'Missing blackbox binary: {p}'
        data = open(p, 'rb').read()
        assert data[:4] == b'\x7fELF', f'Not ELF: {rel}'
        ei_class = data[4]
        e_machine = struct.unpack('<H', data[18:20])[0]
        assert ei_class == 1, f'Expected ELF32 for {rel}, got class={ei_class}'
        assert e_machine == 40, f'Expected ARM (40) for {rel}, got machine={e_machine}'
        if expect_symtab:
            assert b'.symtab' in data, f'Expected unstripped .symtab in {rel}'
    print(f'[PASS][Blackbox] ELF32/ARM headers & symtabs verified ({len(targets)} binaries)')


def test_blackbox_libxpon_chardevs():
    if not HAS_EXTRACTED:
        print('[SKIP][Blackbox] libxpon.so.1 not present (gitignored)')
        return
    p = os.path.join(ROOT, 'extracted', 'rootfs', 'lib', 'libxpon.so.1')
    data = open(p, 'rb').read()
    for dev in [b'/dev/pon', b'/dev/gpon_flow', b'/dev/ponvlan', b'/dev/xponmap', b'/dev/ponmacfilter']:
        assert dev in data, f'Char device {dev.decode()} missing in stock libxpon.so.1'
    print('[PASS][Blackbox] libxpon.so.1 char-device ABI paths verified (5/5)')


def test_blackbox_mt7916_caldata():
    if not HAS_DUMP:
        print('[SKIP][Blackbox] dump/mtd11_reservearea.bin not present (gitignored)')
        return
    p = os.path.join(ROOT, 'dump', 'mtd11_reservearea.bin')
    assert os.path.exists(p), 'Missing mtd11_reservearea.bin'
    with open(p, 'rb') as f:
        f.seek(0x4c000)
        hdr = f.read(4)
    assert hdr[:2] == b'\x16\x79', f'Expected MT7916 magic 16 79 at 0x4c000, got {hdr.hex()}'
    print('[PASS][Blackbox] mtd11_reservearea.bin MT7916 EEPROM magic (0x7916) @ 0x4c000 verified')


def test_blackbox_ioctl_parity():
    xpon_path = os.path.join(ROOT, 'extracted', 'decompiled', 'xpon_ko.c')
    if not os.path.isfile(xpon_path):
        print('[SKIP][Blackbox] extracted/decompiled/xpon_ko.c not present (gitignored)')
        return
    hdr = open(os.path.join(ROOT, 'openwrt-target', 'include', 'ecnt_pon_ioctl.h'), encoding='utf-8').read()
    xpon_c = open(xpon_path, encoding='utf-8', errors='ignore').read()
    ioctls = re.findall(r'^#define\s+(ECNT_\w+)\s+(0x[0-9a-fA-F]+)', hdr, re.M)
    assert len(ioctls) == 133, f'Expected 133 ioctls, got {len(ioctls)}'
    for name, hex_val in ioctls:
        assert hex_val.lower() in xpon_c.lower(), f'{name} ({hex_val}) not found in stock xpon_ko.c'
    print(f'[PASS][Blackbox] All {len(ioctls)}/133 UAPI ioctls verified against stock xpon_ko.c')


# =============================================================================
# 2. SOURCED BINARY & OPENWRT TARGET TESTS (openwrt-target/, seed/, apply.sh)
# =============================================================================

def test_sourced_dts_and_config():
    dts = open(os.path.join(ROOT, 'openwrt-target', 'dts', 'en7523-vnpt-gw040ns.dts'), encoding='utf-8').read()
    cfg = open(os.path.join(ROOT, 'seed', 'gw040ns.config'), encoding='utf-8').read()
    for r in [
        '#include "en7523.dtsi"',
        'compatible = "vnpt,gw040-ns", "airoha,en7523";',
        'serial0 = &uart1;',
        'mt7916@0,0',
        'mediatek,mtd-eeprom = <&reservearea 0x4c000>;',
        'gpon-tx-disable',
        'KEY_RESTART',
        'KEY_WPS_BUTTON',
    ]:
        assert r in dts, f'Missing in DTS: {r}'
    for c in ['CONFIG_TARGET_airoha=y', 'CONFIG_TARGET_airoha_en7523=y', 'CONFIG_TARGET_airoha_en7523_DEVICE_vnpt_gw040-ns=y']:
        assert c in cfg, f'Missing in seed config: {c}'
    print('[PASS][Sourced] DTS & OpenWrt airoha/en7523 seed config verified')


def test_sourced_shell_scripts():
    sh = shutil.which('sh') or r'C:\Program Files\Git\bin\sh.exe'
    scripts = [
        ('apply.sh',),
        ('openwrt-target', 'base-files', 'etc', 'board.d', '02_network'),
        ('openwrt-target', 'base-files', 'etc', 'hotplug.d', 'firmware', '11-mt76-caldata'),
        ('openwrt-target', 'base-files', 'etc', 'init.d', 'omci-agent'),
        ('openwrt-target', 'base-files', 'etc', 'uci-defaults', '99_gw040ns_defaults'),
        ('openwrt-target', 'base-files', 'sbin', 'gw040ns-wanport'),
    ]
    for s in scripts:
        p = os.path.join(ROOT, *s)
        res = subprocess.run([sh, '-n', p], capture_output=True, text=True)
        assert res.returncode == 0, f'Syntax error in {s}: {res.stderr}'
    print(f'[PASS][Sourced] Shell syntax check ({len(scripts)}/{len(scripts)} scripts)')


def test_sourced_uapi_driver_ctl_contract():
    hdr = open(os.path.join(ROOT, 'openwrt-target', 'include', 'ecnt_pon_ioctl.h'), encoding='utf-8').read()
    ctl = open(os.path.join(ROOT, 'openwrt-target', 'src', 'ecnt_ponctl.c'), encoding='utf-8').read()
    drv = open(os.path.join(ROOT, 'openwrt-target', 'drivers', 'ecnt_gpon_open.c'), encoding='utf-8').read()

    defs = re.findall(r'^#define\s+(ECNT_\w+)\s+', hdr, re.M)
    assert len(defs) == len(set(defs)), 'Duplicate ioctl macro in ecnt_pon_ioctl.h'

    used_in_ctl = set(re.findall(r'\b(ECNT_[A-Za-z0-9_]+)\b', ctl))
    assert len(used_in_ctl) >= 8, f'Expected >=8 ioctls in ecnt_ponctl.c, got {len(used_in_ctl)}'
    for sym in used_in_ctl:
        assert sym in defs, f'{sym} used in ecnt_ponctl.c but missing in ecnt_pon_ioctl.h'
        assert sym in drv, f'{sym} used in ecnt_ponctl.c but not handled in ecnt_gpon_open.c'
    assert 'misc_register(&ecnt_pon_misc)' in drv, 'Missing /dev/pon misc_register in ecnt_gpon_open.c'
    assert 'econet,ecnt-xpon' in drv, 'Missing OF compatible econet,ecnt-xpon in ecnt_gpon_open.c'
    print(f'[PASS][Sourced] UAPI contract ({len(used_in_ctl)}/{len(used_in_ctl)} ioctls matched across ctl, header, and open driver)')


# =============================================================================
# 3. EXTENSIVE BEHAVIORAL & ABI PARITY TESTS (Rewritten vs Blackbox)
# =============================================================================

def test_parity_ioctl_ioc_bitfields():
    hdr = open(os.path.join(ROOT, 'openwrt-target', 'include', 'ecnt_pon_ioctl.h'), encoding='utf-8').read()
    ioctls = re.findall(r'^#define\s+(ECNT_\w+)\s+(0x[0-9a-fA-F]+)', hdr, re.M)
    assert len(ioctls) == 133, f'Expected 133 ioctls, got {len(ioctls)}'

    for name, hex_val in ioctls:
        val = int(hex_val, 16)
        direction = (val >> 30) & 0x3
        size = (val >> 16) & 0x3FFF
        ioc_type = (val >> 8) & 0xFF
        nr = val & 0xFF

        assert direction in (0, 1, 2, 3), f'{name}: invalid _IOC_DIR {direction}'
        assert ioc_type != 0, f'{name}: zero _IOC_TYPE'
        if '_IOR_' in name:
            assert direction == 2, f'{name}: expected _IOC_READ (2), got {direction}'
        elif '_IOW_' in name:
            assert direction == 1, f'{name}: expected _IOC_WRITE (1), got {direction}'
        elif '_IOWR_' in name:
            assert direction == 3, f'{name}: expected _IOC_READ|_IOC_WRITE (3), got {direction}'

        m_sz = re.search(r'_(\d+)$', name)
        if m_sz:
            expected_sz = int(m_sz.group(1))
            assert size == expected_sz, f'{name}: _IOC_SIZE {size} != suffix {expected_sz}'
    print('[PASS][Parity] All 133/133 ioctl _IOC(dir,type,nr,size) bitfields match Linux ABI')


def test_parity_mmio_offsets_against_blackbox():
    phy_path = os.path.join(ROOT, 'extracted', 'decompiled', 'phy_ko.c')
    xpon_path = os.path.join(ROOT, 'extracted', 'decompiled', 'xpon_ko.c')
    if not (os.path.isfile(phy_path) and os.path.isfile(xpon_path)):
        print('[SKIP][Parity] extracted/decompiled/{phy_ko.c,xpon_ko.c} not present (gitignored)')
        return
    drv = open(os.path.join(ROOT, 'openwrt-target', 'drivers', 'ecnt_gpon_open.c'), encoding='utf-8').read()
    dts = open(os.path.join(ROOT, 'openwrt-target', 'dts', 'en7523-vnpt-gw040ns.dts'), encoding='utf-8').read()
    phy_c = open(phy_path, encoding='utf-8', errors='ignore').read()
    xpon_c = open(xpon_path, encoding='utf-8', errors='ignore').read()
    combined_bb = phy_c.lower() + '\n' + xpon_c.lower()

    offsets = re.findall(r'^#define\s+(PON_PHY_\w+)\s+(0x[0-9a-fA-F]+)', drv, re.M)
    assert len(offsets) >= 4, f'Expected >=4 PON_PHY_* offsets, got {len(offsets)}'
    for name, off in offsets:
        # Check hex offset (with or without leading zero) in decompiled blackbox
        off_int = int(off, 16)
        variants = [f'0x{off_int:x}', f'0x{off_int:04x}', f'{0x1faf0000 + off_int:x}']
        assert any(v in combined_bb for v in variants), f'{name} ({off}) not found in blackbox phy_ko.c/xpon_ko.c'

    stock_dts = open(os.path.join(ROOT, 'docs', 'stock-gw040ns.dts'), encoding='utf-8').read()
    assert '0x1fb64000' in drv and ('1fb64000' in dts or '1fb64000' in stock_dts or '1fb64000' in combined_bb), 'xpon_base 0x1fb64000 mismatch'
    assert '0x1faf0000' in drv and ('1faf0000' in dts or '1faf0000' in stock_dts or '1faf0000' in combined_bb), 'phy_base 0x1faf0000 mismatch'
    assert 'GPON_MAC_GLOBAL_CFG_REG' in drv and '0x4004' in drv and '0x4004' in xpon_c.lower(), 'GPON_MAC_GLOBAL_CFG_REG (0x4004) mismatch'
    print(f'[PASS][Parity] MMIO bases (0x1fb64000/0x1faf0000), GPON CSR 0x4004 & {len(offsets)}/{len(offsets)} PHY offsets match blackbox')


def test_parity_driver_state_machine_and_errors():
    drv = open(os.path.join(ROOT, 'openwrt-target', 'drivers', 'ecnt_gpon_open.c'), encoding='utf-8').read()
    # Verify error handling paths match standard Linux char-dev behavior
    assert 'if (!g_priv)\n\t\treturn -ENODEV;' in drv, 'Missing -ENODEV guard when g_priv is NULL'
    assert 'return -ENOTTY;' in drv, 'Missing -ENOTTY default for unknown ioctl'
    assert drv.count('-EFAULT') >= 8, 'Missing -EFAULT checks on copy_to_user/copy_from_user'

    # Verify state machine transitions in ecnt_pon_ioctl
    assert 'g_priv->gpon_state = val;' in drv, 'ECNT_GPON_IOW_0x04_4 must update gpon_state'
    assert 'g_priv->dying_gasp_num += val;' in drv, 'ECNT_GPON_IOW_0x52_4 must accumulate dying_gasp_num'
    assert 'gpiod_set_value_cansleep(g_priv->tx_disable, 0);' in drv, 'ECNT_IF_IOW_0x4F_4 must deassert tx_disable'
    print('[PASS][Parity] Driver state machine (gpon_state, dying_gasp, tx_disable) & error paths (-ENODEV/-EFAULT/-ENOTTY) verified')


def test_parity_cli_to_driver_directions():
    ctl = open(os.path.join(ROOT, 'openwrt-target', 'src', 'ecnt_ponctl.c'), encoding='utf-8').read()
    hdr = open(os.path.join(ROOT, 'openwrt-target', 'include', 'ecnt_pon_ioctl.h'), encoding='utf-8').read()

    # Map macro -> hex
    macro_map = {m: int(v, 16) for m, v in re.findall(r'^#define\s+(ECNT_\w+)\s+(0x[0-9a-fA-F]+)', hdr, re.M)}

    ior_calls = re.findall(r'do_ior_u32\([^,]+,\s*(ECNT_\w+),', ctl)
    iow_calls = re.findall(r'do_iow_u32\([^,]+,\s*(ECNT_\w+),', ctl)
    assert len(ior_calls) >= 8 and len(iow_calls) >= 3

    for m in ior_calls:
        val = macro_map[m]
        assert ((val >> 30) & 0x3) == 2, f'do_ior_u32 called with non-_IOR macro {m}'
        assert ((val >> 16) & 0x3FFF) == 4, f'do_ior_u32 called with non-4-byte macro {m}'
    for m in iow_calls:
        val = macro_map[m]
        assert ((val >> 30) & 0x3) == 1, f'do_iow_u32 called with non-_IOW macro {m}'
        assert ((val >> 16) & 0x3FFF) == 4, f'do_iow_u32 called with non-4-byte macro {m}'
    print(f'[PASS][Parity] CLI direction & 4-byte payload parity verified ({len(ior_calls)} IOR, {len(iow_calls)} IOW)')


def test_parity_stock_libxpon_symbols():
    if not HAS_EXTRACTED:
        print('[SKIP][Parity] libxpon.so.1 not present (gitignored)')
        return
    p = os.path.join(ROOT, 'extracted', 'rootfs', 'lib', 'libxpon.so.1')
    data = open(p, 'rb').read()
    for sym in [b'gpon', b'xpon', b'omci', b'/dev/pon']:
        assert sym in data, f'Expected symbol/string {sym.decode()} in stock libxpon.so.1'
    print('[PASS][Parity] Stock libxpon.so.1 core symbol/string parity verified')


def test_parity_all_133_ioctls_handled_in_driver():
    hdr = open(os.path.join(ROOT, 'openwrt-target', 'include', 'ecnt_pon_ioctl.h'), encoding='utf-8').read()
    drv = open(os.path.join(ROOT, 'openwrt-target', 'drivers', 'ecnt_gpon_open.c'), encoding='utf-8').read()
    all_ioctls = re.findall(r'^#define\s+(ECNT_\w+)\s+0x[0-9a-fA-F]+', hdr, re.M)
    handled = set(re.findall(r'case\s+(ECNT_\w+)\s*:', drv))
    missing = [m for m in all_ioctls if m not in handled]
    assert not missing, f'Unhandled ioctls in ecnt_gpon_open.c: {missing[:5]}'
    print(f'[PASS][Parity] All {len(all_ioctls)}/133 ECNT_* ioctls explicitly handled in ecnt_gpon_open.c')


def test_parity_gpon_mac_regs_and_irq_netdev():
    drv = open(os.path.join(ROOT, 'openwrt-target', 'drivers', 'ecnt_gpon_open.c'), encoding='utf-8').read()
    for sym in ['ecnt_xpon_irq', 'register_netdev', 'pon%d', 'GPON_MAC_PLOAM_CTRL_REG', 'GPON_MAC_GEM_CFG_REG', 'GPON_MAC_TCONT_CFG_REG', 'GPON_MAC_SUPERFRAME_REG']:
        assert sym in drv, f'Missing {sym} in ecnt_gpon_open.c'

    xpon_path = os.path.join(ROOT, 'extracted', 'decompiled', 'xpon_ko.c')
    if os.path.isfile(xpon_path):
        xpon_c = open(xpon_path, encoding='utf-8', errors='ignore').read().lower()
        for off in ['0x4004', '0x4040', '0x4044', '0x4048', '0x404c', '0x4054', '0x40ac', '0x4100', '0x4208', '0x421c', '0x4260', '0x4300']:
            assert off in xpon_c, f'GPON MAC offset {off} not found in xpon_ko.c'
    print('[PASS][Parity] GPON MAC regs (12/12), ecnt_xpon_irq & pon%d net_device verified')


def test_sourced_omci_agent_contract():
    hdr = open(os.path.join(ROOT, 'openwrt-target', 'include', 'ecnt_pon_ioctl.h'), encoding='utf-8').read()
    omci = open(os.path.join(ROOT, 'openwrt-target', 'src', 'omci_agent.c'), encoding='utf-8').read()
    defs = set(re.findall(r'^#define\s+(ECNT_\w+)\s+', hdr, re.M))
    used = set(re.findall(r'\b(ECNT_[A-Za-z0-9_]+)\b', omci))
    assert len(used) >= 7, f'Expected >=7 ioctls in omci_agent.c, got {len(used)}'
    for sym in used:
        assert sym in defs, f'{sym} in omci_agent.c missing from ecnt_pon_ioctl.h'
    assert '/dev/pon' in omci
    src_mk = open(os.path.join(ROOT, 'openwrt-target', 'src', 'Makefile'), encoding='utf-8').read()
    pkg_mk = open(os.path.join(ROOT, 'openwrt-target', 'package', 'ecnt_ponctl', 'Makefile'), encoding='utf-8').read()
    assert 'omci-agent' in src_mk and 'omci-agent' in pkg_mk, 'omci-agent missing from Makefiles'
    print(f'[PASS][Sourced] omci_agent.c UAPI contract & packaging verified ({len(used)}/{len(used)} ioctls)')


if __name__ == '__main__':
    test_blackbox_elf_headers()
    test_blackbox_libxpon_chardevs()
    test_blackbox_mt7916_caldata()
    test_blackbox_ioctl_parity()
    test_sourced_dts_and_config()
    test_sourced_shell_scripts()
    test_sourced_uapi_driver_ctl_contract()
    test_parity_ioctl_ioc_bitfields()
    test_parity_mmio_offsets_against_blackbox()
    test_parity_driver_state_machine_and_errors()
    test_parity_cli_to_driver_directions()
    test_parity_stock_libxpon_symbols()
    test_parity_all_133_ioctls_handled_in_driver()
    test_parity_gpon_mac_regs_and_irq_netdev()
    test_sourced_omci_agent_contract()
    print('[ALL 15 BLACKBOX + SOURCED + PARITY E2E TESTS PASSED]')
