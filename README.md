# VNPT iGate GW040-NS — OpenWrt Port (Archived / RE Reference)

> **Archived / Redirect:** For a production-ready OpenWrt build with working **GPON O5, OMCI, PPPoE IPv4/IPv6, and prebuilt releases**, use **[gianguyen14/gw040ns-openwrt](https://github.com/gianguyen14/gw040ns-openwrt)**.
>
> This repository is kept as a reverse-engineering reference for the stock VNPT GW040-NS firmware (`/dev/pon` 133-ioctl ABI, MMIO register map, and E2E parity tests).

[![CI](https://github.com/Ming2k8-Coder/GW040-NS_openwrt/actions/workflows/ci.yml/badge.svg)](https://github.com/Ming2k8-Coder/GW040-NS_openwrt/actions/workflows/ci.yml)
[![Security Scan](https://github.com/Ming2k8-Coder/GW040-NS_openwrt/actions/workflows/security.yml/badge.svg)](https://github.com/Ming2k8-Coder/GW040-NS_openwrt/actions/workflows/security.yml)
[![Build OpenWrt](https://github.com/Ming2k8-Coder/GW040-NS_openwrt/actions/workflows/firmware.yml/badge.svg)](https://github.com/Ming2k8-Coder/GW040-NS_openwrt/actions/workflows/firmware.yml)
[![License: GPL-2.0-or-later](https://img.shields.io/badge/License-GPL--2.0--or--later-blue.svg)](LICENSE)

OpenWrt board support, hardware reverse-engineering documentation, and diagnostic tooling for the **VNPT iGate GW040-NS** GPON ONT (`airoha,en7523` / `econet,en7523`).

> **Warning:** Flashing an ISP-provisioned GPON ONT can permanently brick the unit if `mtd0` (`bootloader`), `mtd1` (`romfile`), or `mtd11` (`reservearea`) are overwritten. Always back up all 12 MTD partitions and test `initramfs-kernel.bin` over UART + TFTP first. See [SECURITY.md](SECURITY.md) and [BUILD.md](BUILD.md).

## Port Status

| Subsystem | Hardware | Status | Notes |
| :--- | :--- | :--- | :--- |
| **SoC / Boot** | Airoha/EcoNet `EN7523` (Dual Cortex-A53, ARMv7, 512 MB DDR3) | Ready (DTS) | `en7523-vnpt-gw040ns.dts`, `uart1` @ `115200 8N1` |
| **SPI NAND** | 128 MB SPI NAND (12 stock MTD partitions) | Ready (DTS) | Preserves `bootloader`, `romfile`, `reservearea` as `read-only` |
| **Ethernet** | MediaTek `MT7530` GSW (4x GbE LAN, no RJ45 WAN) | Configured | `02_network` + `gw040ns-wanport` (`eth0.1` LAN/WAN2 toggle) |
| **Wi-Fi 6 DBDC** | MediaTek `MT7916` (`pcie0`, AX3000) | Configured | EEPROM @ `reservearea` `0x4c000` (`4096` B) + MAC patch |
| **LEDs & Keys** | 5 LEDs + Reset / WPS buttons | Verified | Mapped from stock `led.conf` and `/proc/cmdline` |
| **GPON / BOSA** | `MT7570` BOSA (`i2c@1fbf8000` SIF), `xpon@1fb64000` | Documented / WIP | TX laser safely disabled via `&gpio1 6` hog; 133 `/dev/pon` ioctls mapped |
| **Sysupgrade** | OpenWrt-to-OpenWrt flash | Testing needed | Verify `initramfs` bootlog before writing `mtd4`/`mtd7` |

## Verified Hardware Summary

- **SoC:** `airoha,en7523` (Dual-core ARMv7 Cortex-A53, `arm,gic-v3`, `arm,psci-0.2`, 512 MB DDR3)
- **Serial Console:** `ttyS0,115200n8` (`uart1` @ `0x1fbf0000`)
- **Ethernet Switch:** `MT7530` GSW (`0xbfb5fffc`), 4x LAN (`eth0.1`–`eth0.4`), no physical RJ45 WAN
- **Wi-Fi 6 DBDC:** MediaTek `MT7916` on `pcie0` (`0x14c3:0x790a` / `0x14c3:0x7906`), calibration EEPROM in `reservearea` (`mtd11`) @ `0x4c000` (`4096` bytes)
- **GPON / BOSA:** `xpon@1fb64000`, `pon_phy@1faf0000`, `pon_hsgmii@1fa65000`, `MT7570` BOSA over `i2c@1fbf8000` (`SIF`), TX laser disable on `&gpio1 6` (GPIO `38`)
- **LEDs & Buttons (`led.conf` + `/proc/cmdline`):**
  - LEDs: Power (`GPIO 27`), Internet (`GPIO 1`), LOS (`GPIO 3`), PON (`GPIO 10`), LAN (`GPIO 12`)
  - Buttons (`gpio-keys`): Reset (`GPIO 0`), WPS (`GPIO 9`)
- **Sanitized Stock `/proc/cmdline`:**
  ```text
  sdram_conf=0x00108893 vendor_name=ECONET Technologies Corp. product_name=xPON ONU ethaddr=xx:xx:xx:xx:xx:xx snmp_sysobjid=1.2.3.4.5 country_code=ff ether_gpio=0c power_gpio=1B1B dsl_gpio=0a internet_gpio=01 multi_upgrade_gpio=0b0a03010604051b1a00000000000000 onu_type=2 qdma_init=33 root=/dev/mtdblock6 ro console=ttyS0,115200n8 earlycon bootflag=1 serdes_sel=0
  ```

## Quick Start

```sh
git clone https://github.com/openwrt/openwrt.git
cd openwrt
./scripts/feeds update -a && ./scripts/feeds install -a
../GW040-NS_openwrt/apply.sh .
make defconfig
make -j"$(nproc)"
```

See [BUILD.md](BUILD.md) for prerequisites, `menuconfig` options, and safe UART/TFTP `initramfs` testing steps.

## Documentation

| Document | Description |
| :--- | :--- |
| [BUILD.md](BUILD.md) | OpenWrt buildroot setup, overlay application, and UART/TFTP test guide |
| [docs/hardware-verification.md](docs/hardware-verification.md) | Live stock hardware report (`cpuinfo`, PCIe, `/proc/mtd`, network interfaces) |
| [docs/openwrt-driver-architecture.md](docs/openwrt-driver-architecture.md) | Driver porting plan and OpenWrt subsystem mapping |
| [docs/gpon-register-and-ioctl-map.md](docs/gpon-register-and-ioctl-map.md) | EN7523 GPON MMIO register map, hooks, and `/dev/pon` ioctl reference |
| [docs/omci-userspace-map.md](docs/omci-userspace-map.md) | Stock OMCI / `ponmgr` / `libxpon` userspace architecture |
| [docs/GW040NS_MASTER_GUIDE.md](docs/GW040NS_MASTER_GUIDE.md) | Vietnamese technical handbook (stock shell, MTD backups, TR-069, VLANs) |
| [docs/UPSTREAM_PR_CHECKLIST.md](docs/UPSTREAM_PR_CHECKLIST.md) | Requirements tracker for upstream `openwrt/openwrt` submission |
| [docs/OPENWRT_TOH_DRAFT.txt](docs/OPENWRT_TOH_DRAFT.txt) | Draft OpenWrt Wiki Table of Hardware (ToH) dataentry |

## Repository Structure

```text
GW040-NS_openwrt/
├── .github/                        # CI workflows (lint, firmware build) & issue/PR templates
├── apply.sh                        # Overlay installer for OpenWrt buildroot
├── BUILD.md                        # Build & safe TFTP/UART test instructions
├── CONTRIBUTING.md                 # Coding standards & PR guidelines
├── SECURITY.md                     # Hardware flashing safety & PII redaction policy
├── LICENSE                         # GNU General Public License v2.0
├── seed/
│   └── gw040ns.config              # OpenWrt .config seed (airoha/en7523)
├── openwrt-target/
│   ├── dts/en7523-vnpt-gw040ns.dts # Device Tree (upstream en7523.dtsi based)
│   ├── image/gw040ns.mk            # Image build definition
│   ├── include/ecnt_pon_ioctl.h    # Extracted /dev/pon UAPI ioctl header (133 ioctls)
│   ├── src/                        # ecnt_ponctl GPON diagnostic CLI & Makefile
│   └── base-files/                 # 02_network, 11-mt76-caldata, uci-defaults, gw040ns-wanport
├── docs/                           # Hardware verification, register maps, stock DTS, guides
├── scripts/
│   ├── re/                         # Cross-platform FIT/SquashFS/Ghidra extraction & RE scripts
│   └── device/                     # Live SSH/Telnet GPON probing scripts
└── dump/
    └── MD5SUMS.txt                 # Checksums for local SPI NAND backups (gitignored)
```

## Contributing & License

Contributions, hardware revision reports, and UART bootlogs are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).
Licensed under [GPL-2.0-or-later](LICENSE), matching the Linux kernel and OpenWrt.
