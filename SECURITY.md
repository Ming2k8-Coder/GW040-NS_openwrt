# Security & Hardware Safety Policy

## Hardware Flashing Safety

Flashing third-party firmware onto an ISP-provisioned GPON ONT carries a permanent brick risk if critical partitions are overwritten.

- **Never overwrite `mtd0` (`bootloader`), `mtd1` (`romfile`), or `mtd11` (`reservearea`).** These partitions contain U-Boot, RF calibration EEPROM (`MT7916`), and unique optical/GPON calibration data.
- **Always back up all 12 MTD partitions** and verify checksums before attempting any flash writes.
- **Test with `initramfs-kernel.bin` over UART (`115200 8N1`) + TFTP first** before writing `sysupgrade.bin` to SPI NAND.

## Privacy & Redaction

When contributing logs, `/proc/cmdline` dumps, or `dmesg` output:

- Redact your device's **GPON serial number (`xponSN`)**, **MAC address (`ethaddr`)**, **PPPoE credentials**, and **ISP-assigned WAN/TR-069 IP addresses**.
- Do **not** commit binary flash dumps (`dump/*.bin`), extracted root filesystems (`extracted/`), or proprietary binaries.

## Reporting Security Issues

If you discover a security vulnerability in the scripts, board support code, or documentation in this repository, please open a [GitHub Security Advisory](https://github.com/Ming2k8-Coder/GW040-NS_openwrt/security/advisories/new) or contact the maintainer privately rather than posting unredacted credentials or live subscriber endpoints in public issues.
