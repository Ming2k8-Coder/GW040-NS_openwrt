# OpenWrt Upstream PR Checklist — VNPT iGate GW040-NS

This checklist tracks the requirements for submitting official device support to `openwrt/openwrt` (`airoha: add support for VNPT iGate GW040-NS`).

## 1. Device Tree (`en7523-vnpt-gw040ns.dts`)
- [x] SPDX header: `// SPDX-License-Identifier: (GPL-2.0-only OR BSD-2-Clause)`
- [x] `compatible = "vnpt,gw040-ns", "airoha,en7523";`
- [x] `aliases` for `serial0`, `led-boot`, `led-failsafe`, `led-running`, `led-upgrade`
- [x] `gpio-leds` and `gpio-keys` verified against stock `led.conf` and `/proc/cmdline`
- [x] `&pcie0` and `&pcie1` enabled for MT7916 dual-band radios
- [ ] Verify `mtd` partition layout matches stock bootloader and safe `ubi` / `tclinux` offsets on hardware

## 2. Target Image & Base Files
- [x] `openwrt-target/image/gw040ns.mk`: `SUPPORTED_DEVICES` set, `DEVICE_PACKAGES` contains only hardware drivers (`kmod-mt7915e kmod-mt7916-firmware`), no `luci` or `wpad-openssl`
- [x] `02_network`: LAN/WAN switch port mapping configured (`gw040ns-wanport` supports DHCP/PPPoE/VLAN on `eth0.1`)
- [x] `11-mt76-caldata`: MT7916 calibration data extracted from `reservearea` (`mtd11`) @ `0x4c000`
- [x] `openwrt-target/package/ecnt_ponctl/`: OpenWrt buildroot package Makefile integrated in `apply.sh`
- [ ] Verify `sysupgrade` works cleanly from OpenWrt to OpenWrt without overwriting `reservearea`

## 3. Upstream PR Submission Requirements
- [ ] Commit title format: `airoha: add support for VNPT iGate GW040-NS`
- [ ] Commit body includes:
  - Hardware specs (SoC, RAM, Flash, Switch, Wi-Fi, GPON BOSA)
  - Flashing instructions (UART/TFTP `initramfs` + `sysupgrade`)
  - Full verified `dmesg` / serial bootlog from `initramfs` and `sysupgrade`
- [ ] `Signed-off-by:` tag present (`git commit -s`)
