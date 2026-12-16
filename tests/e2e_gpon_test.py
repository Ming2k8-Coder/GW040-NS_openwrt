import os, re, subprocess

ROOT = r'D:\Projects\GW040-NS_openwrt'

def test_dts():
    dts = open(os.path.join(ROOT, 'openwrt-target', 'dts', 'en7523-vnpt-gw040ns.dts'), encoding='utf-8').read()
    required = [
        '#include "en7523.dtsi"',
        'compatible = "vnpt,gw040-ns", "airoha,en7523";',
        'serial0 = &uart1;',
        'mt7916@0,0',
        'mediatek,mtd-eeprom = <&reservearea 0x4c000>;',
        'gpon-tx-disable',
        'KEY_RESTART',
        'KEY_WPS_BUTTON',
    ]
    for r in required:
        assert r in dts, f'Missing in DTS: {r}'
    print('[PASS] DTS structure & required nodes')

def test_shell_scripts():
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
    print(f'[PASS] Shell syntax check ({len(scripts)}/{len(scripts)} scripts)')

def test_ioctl_uapi_contract():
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
    print(f'[PASS] UAPI ioctl contract ({len(defs)} defined, {len(used_in_ctl)}/{len(used_in_ctl)} matched across ctl & driver)')

if __name__ == '__main__':
    test_dts()
    test_shell_scripts()
    test_ioctl_uapi_contract()
    print('[ALL E2E TESTS PASSED]')
