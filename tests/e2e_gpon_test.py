import os
import re
import struct
import subprocess

ROOT = r'D:\Projects\GW040-NS_openwrt'


# =============================================================================
# 1. BLACKBOX BINARY TESTS (Stock extracted ELF binaries, .ko, and flash dumps)
# =============================================================================

def test_blackbox_elf_headers():
    rootfs = os.path.join(ROOT, 'extracted', 'rootfs')
    targets = [
        (r'lib\modules\xpon.ko', True),
        (r'lib\modules\phy.ko', True),
        (r'lib\modules\tcledctrl.ko', True),
        (r'lib\modules\eth.ko', True),
        (r'lib\libxpon.so.1', False),
        (r'userfs\bin\omci', False),
    ]
    for rel, expect_symtab in targets:
        p = os.path.join(rootfs, rel)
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
    p = os.path.join(ROOT, 'extracted', 'rootfs', 'lib', 'libxpon.so.1')
    data = open(p, 'rb').read()
    for dev in [b'/dev/pon', b'/dev/gpon_flow', b'/dev/ponvlan', b'/dev/xponmap', b'/dev/ponmacfilter']:
        assert dev in data, f'Char device {dev.decode()} missing in stock libxpon.so.1'
    print('[PASS][Blackbox] libxpon.so.1 char-device ABI paths verified (5/5)')


def test_blackbox_mt7916_caldata():
    p = os.path.join(ROOT, 'dump', 'mtd11_reservearea.bin')
    assert os.path.exists(p), 'Missing mtd11_reservearea.bin'
    with open(p, 'rb') as f:
        f.seek(0x4c000)
        hdr = f.read(4)
    assert hdr[:2] == b'\x16\x79', f'Expected MT7916 magic 16 79 at 0x4c000, got {hdr.hex()}'
    print('[PASS][Blackbox] mtd11_reservearea.bin MT7916 EEPROM magic (0x7916) @ 0x4c000 verified')


def test_blackbox_ioctl_parity():
    hdr = open(os.path.join(ROOT, 'openwrt-target', 'include', 'ecnt_pon_ioctl.h'), encoding='utf-8').read()
    xpon_c = open(os.path.join(ROOT, 'extracted', 'decompiled', 'xpon_ko.c'), encoding='utf-8', errors='ignore').read()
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
    sh = r'C:\Program Files\Git\bin\sh.exe'
    scripts = [
        r'apply.sh',
        r'openwrt-target\base-files\etc\board.d\02_network',
        r'openwrt-target\base-files\etc\hotplug.d\firmware\11-mt76-caldata',
        r'openwrt-target\base-files\etc\uci-defaults\99_gw040ns_defaults',
        r'openwrt-target\base-files\sbin\gw040ns-wanport',
    ]
    for s in scripts:
        p = os.path.join(ROOT, s)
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


if __name__ == '__main__':
    test_blackbox_elf_headers()
    test_blackbox_libxpon_chardevs()
    test_blackbox_mt7916_caldata()
    test_blackbox_ioctl_parity()
    test_sourced_dts_and_config()
    test_sourced_shell_scripts()
    test_sourced_uapi_driver_ctl_contract()
    print('[ALL 7 BLACKBOX + SOURCED E2E TESTS PASSED]')
