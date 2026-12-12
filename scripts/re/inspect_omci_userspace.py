import os, re

base = r'D:\Projects\GW040-NS_openwrt\extracted\rootfs'
bins = [
    r'userfs\bin\omci',
    r'userfs\bin\ponmgr',
    r'lib\libxpon.so.1',
    r'lib\libapi_omci_lib.so.2.2.2',
    r'lib\libapi_omci_adpt.so.1.0.0',
]

out_lines = ['# GW040-NS Userspace GPON/OMCI Reverse Analysis', '']

for b in bins:
    p = os.path.join(base, b)
    d = open(p, 'rb').read()
    strs = [s.decode('ascii', 'ignore') for s in re.findall(rb'[ -~]{5,}', d)]
    devs = sorted(set(s for s in strs if '/dev/' in s or '/proc/' in s or 'tc3162' in s))
    apis = sorted(set(s for s in strs if any(k in s.lower() for k in ['xpon_', 'gpon_', 'omci_', 'pon_'])))
    out_lines.append(f'## `{b}` ({len(d)} bytes)')
    if devs:
        out_lines.append('- **Devices / Proc:** ' + ', '.join(f'`{x}`' for x in devs[:25]))
    out_lines.append(f'- **API/Symbol Strings ({len(apis)}):** ' + ', '.join(f'`{x}`' for x in apis[:35]))
    out_lines.append('')

out_p = r'D:\Projects\GW040-NS_openwrt\docs\omci-userspace-map.md'
with open(out_p, 'w', encoding='utf-8') as f:
    f.write('\n'.join(out_lines) + '\n')
print(f'Wrote {out_p}')
for l in out_lines:
    print(l[:180])
