# Hardware Verification (Live Stock Firmware)

Captured via read-only SSH inspection on a live **VNPT iGate GW040-NS** running stock firmware (`Linux tc 4.4.115 #4 SMP Thu Mar 5 13:50:33 ICT 2025 armv7l`).

## CPU (`/proc/cpuinfo`)

- **Architecture:** ARMv7 Processor rev 4 (`v7l`), Dual-core Cortex-A53 (`CPU implementer: 0x41`, `CPU part: 0xd03`, `CPU revision: 4`)
- **Features:** `half thumb fastmult edsp tls idiva idivt lpae evtstrm crc32`

## PCIe Devices (`/sys/bus/pci/devices/`)

| BDF | Vendor:Device | Description |
| :--- | :--- | :--- |
| `0000:00:00.0` | `0x14c3:0x0810` | Airoha EN7523 PCIe Root Port 0 |
| `0000:00:01.0` | `0x14c3:0x0811` | Airoha EN7523 PCIe Root Port 1 |
| `0000:01:00.0` | `0x14c3:0x790a` | MediaTek MT7916 Wi-Fi 6 (Radio 0) |
| `0000:02:00.0` | `0x14c3:0x7906` | MediaTek MT7916 Wi-Fi 6 (Radio 1) |

## MTD Partition Layout (`/proc/mtd`)

| Device | Size | Erasesize | Name |
| :--- | :--- | :--- | :--- |
| `mtd0` | `0x00080000` | `0x00020000` | `bootloader` |
| `mtd1` | `0x00040000` | `0x00020000` | `romfile` |
| `mtd2` | `0x0029220a` | `0x00020000` | `kernel` |
| `mtd3` | `0x00cb0000` | `0x00020000` | `rootfs` |
| `mtd4` | `0x01e00000` | `0x00020000` | `tclinux` |
| `mtd5` | `0x00292137` | `0x00020000` | `kernel_slave` |
| `mtd6` | `0x00c70000` | `0x00020000` | `rootfs_slave` |
| `mtd7` | `0x01e00000` | `0x00020000` | `tclinux_slave` |
| `mtd8` | `0x00100000` | `0x00020000` | `config` |
| `mtd9` | `0x00a00000` | `0x00020000` | `userdata` |
| `mtd10` | `0x00a00000` | `0x00020000` | `safedata` |
| `mtd11` | `0x00240000` | `0x00020000` | `reservearea` |

## Network Interfaces (`ip -o link show`)

- **LAN Bridge (`br0`):** `eth0.1`–`eth0.4` (MT7530 switch ports), `ra0`, `rai0` (MT7916 DBDC)
- **GPON / WAN:** `pon`, `omci`, `oam`, `nas0_0`, `nas1_0`, `ppp8`
