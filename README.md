# VNPT iGate GW040-NS — OpenWrt Port Workspace

Thư mục khởi tạo dự án port OpenWrt cho gateway quang **VNPT iGate GW040-NS** (`EcoNet / MediaTek ARMv7`, dual-bank SPI NAND).

## Cấu trúc thư mục

- `dump/` — Bản sao lưu nguyên vẹn 12 phân vùng SPI NAND (`mtd0`–`mtd11`) và `MD5SUMS.txt`
- `docs/` — Tài liệu kỹ thuật thu thập trực tiếp từ thiết bị (`GW040NS_MASTER_GUIDE.md`)
- `scripts/` — Các script SSH/Telnet đọc trạng thái GPON và thiết bị (`query_gpon.py`, `query_gpon_telnet.py`, `probe_subscribers.py`)

## Thông số phần cứng đã xác minh từ thiết bị

- **CPU:** ARMv7 Processor rev 4 (`v7l`, `CPU part: 0xd03` Cortex-A53 32-bit, `lpae`)
- **Vendor / Product (`cmdline`):** `ECONET Technologies Corp.` / `xPON ONU` (`onu_type=2` GPON)
- **RAM:** ~480 MB khả dụng (`480044 KB`)
- **Kernel gốc:** Linux `4.4.115` (Monolithic, không dùng kernel modules `.ko` rời)
- **Bridge & Interfaces gốc:** `br0` gồm `eth0.1`, `eth0.2`, `eth0.3`, `eth0.4`, `ra0`, `rai0`
- **Serial Console:** `ttyS0,115200n8`
- **Kernel Command Line gốc (`/proc/cmdline`):**
  ```text
  sdram_conf=0x00108893 vendor_name=ECONET Technologies Corp. product_name=xPON ONU ethaddr=b8:29:03:20:46:90 snmp_sysobjid=1.2.3.4.5 country_code=ff ether_gpio=0c power_gpio=1B1B username=root password=VnT3ch@dm1n dsl_gpio=0a internet_gpio=01 multi_upgrade_gpio=0b0a03010604051b1a00000000000000 onu_type=2 qdma_init=33 root=/dev/mtdblock6 ro console=ttyS0,115200n8 earlycon bootflag=1 serdes_sel=0 tclinux_info=0xf3ef0f,0x20d4,0x290036,0x292204,0xcac9cb,0xefaa63,0x20d4,0x28ff63,0x292130,0xc685f3
  ```

## Bảng phân vùng Flash MTD (`erasesize = 0x20000` / 128 KB)

| MTD | Size | Name | File |
|---|---|---|---|
| `mtd0` | `0x00080000` | `bootloader` | `dump/mtd0_bootloader.bin` |
| `mtd1` | `0x00040000` | `romfile` | `dump/mtd1_romfile.bin` |
| `mtd2` | `0x0029220a` | `kernel` | `dump/mtd2_kernel.bin` |
| `mtd3` | `0x00cb0000` | `rootfs` | `dump/mtd3_rootfs.bin` |
| `mtd4` | `0x01e00000` | `tclinux` | `dump/mtd4_tclinux.bin` |
| `mtd5` | `0x00292137` | `kernel_slave` | `dump/mtd5_kernel_slave.bin` |
| `mtd6` | `0x00c70000` | `rootfs_slave` | `dump/mtd6_rootfs_slave.bin` |
| `mtd7` | `0x01e00000` | `tclinux_slave` | `dump/mtd7_tclinux_slave.bin` |
| `mtd8` | `0x00100000` | `config` | `dump/mtd8_config.bin` |
| `mtd9` | `0x00a00000` | `userdata` | `dump/mtd9_userdata.bin` |
| `mtd10` | `0x00a00000` | `safedata` | `dump/mtd10_safedata.bin` |
| `mtd11` | `0x00240000` | `reservearea` | `dump/mtd11_reservearea.bin` |

## Trạng thái port OpenWrt

- Đã có full dump SPI NAND và thông số bootloader/GPIO/cmdline.
- Chưa tạo OpenWrt target/DTS/Makefile cho board GW040-NS. Các bước tiếp theo để port:
  1. Unpack `dump/mtd3_rootfs.bin` và `dump/mtd2_kernel.bin` để lấy PCIe/Wi-Fi chip ID (`ra0`/`rai0`), flash partition offset chính xác, và firmware/EEPROM Wi-Fi trong `mtd1_romfile.bin`.
  2. Khởi tạo board profile dựa trên target `econet` (`EN7528`) hoặc `airoha` của OpenWrt kèm initramfs test qua TFTP/UART trước khi đụng vào `tclinux` / `tclinux_slave`.
