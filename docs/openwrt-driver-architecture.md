# GW040-NS OpenWrt Driver & Hardware Architecture Reference

Dựa trên mã giả C dịch ngược từ `eth_ko.c`, `eth_ephy_ko.c`, `xpon_ko.c`, `phy_ko.c`, `fe_core_ko.c`, và `libxpon.so.1`.

## 1. Ethernet Switch (`MT7530` GSW trong `eth_ko.c`)

- **Chip ID Register:** `0xbfb5fffc` (`(val & 0xffff0000) == 0x75300000` -> `MT7530`, `swicVendor = 10`).
- **Port Mapping (`init_ethernet_port_map` trên EN7523):**
  - `lan_port_map[0..3]` = `{ 1, 2, 3, 4 }` -> 4 cổng LAN vật lý nối vào switch port `1`, `2`, `3`, `4` (`eth0.1`–`eth0.4`).
  - `wan_port_id` = `0xffffffff` (không có cổng Ethernet WAN vật lý; uplink đi qua `pon` / `xpon`).

## 2. `/dev/pon` IOCTL Architecture (`pon_mci_ioctl` trong `xpon_ko.c`)

`pon_mci_ioctl` phân nhánh theo magic byte `(cmd >> 8) & 0xff`:

| Magic | Handler | Chức năng |
|---|---|---|
| `0xd7` | `phy_cmd_proc` | Điều khiển PON PHY (`phy.ko`, `0x1faf*`) |
| `0xd8` | `epon_cmd_proc` | EPON MAC |
| `0xd9` | `gpon_cmd_proc` | GPON MAC (PLOAM, ONU ID, SN/Passwd, GEM, T-CONT) |
| `0xda` | `if_cmd_proc` | Cấu hình netdev interface (`pon`, `omci`) |
| `0xdb` | `fdet_cmd_proc` | Frame detection |

## 3. Trình tự nạp GPON từ Userspace (`/usr/script/lib_xpon`)

1. `insmod phy.ko` (`pon_phy@1faf0000`)
2. `insmod xpon.ko` (`xpon@1fb64000`, `pon_hsgmii@1fa65000`)
3. `taskset 2 insmod xpon_int.ko` (đăng ký `xpon_isr` -> `__ECNT_HOOK(0x19, 0)`)
4. `ifconfig pon up` & `ifconfig omci up`
5. `insmod xponmap.ko` & `insmod gpon_flow.ko`
6. Khởi chạy `/userfs/bin/omci` (`dlopen libapi_omci_adpt.so` -> `libxpon.so.1` -> `/dev/pon`, `/dev/gpon_flow`, `/dev/xponmap`, `/dev/ponvlan`).

## 4. Các cờ phần cứng cốt lõi từ `/userfs/profile.cfg` (`248` cờ `=y`)

- **SoC & Flash:** `TCSUPPORT_CPU_EN7523=y`, `TCSUPPORT_NAND_FLASH=y`, `TCSUPPORT_NAND_BMT=y`, `TCSUPPORT_GPON_DUAL_IMAGE=y`, `TCSUPPORT_CT_UPG_PINGPONG=y`.
- **Wi-Fi & Offload:** `TCSUPPORT_FIRST_IF_MT7916D=y`, `TCSUPPORT_WLAN_MT7916D=y`, `TCSUPPORT_NPU=y`, `TCSUPPORT_NPU_WIFI_OFFLOAD=y`, `TCSUPPORT_WLAN_MT7916_TXOFFLOAD=y`.
- **GPON & OMCI:** `TCSUPPORT_WAN_GPON=y`, `TCSUPPORT_OMCI=y`, `TCSUPPORT_OMCI_EXTENDED_MSG=y`, `TCSUPPORT_OMCI_CTC=y`, `TCSUPPORT_OMCI_DOT1AG=y`, `TCSUPPORT_HGU_OMCI_MIB_UPLOAD_PPTP_ETH_UNI=y`, `TCSUPPORT_GPON_MAPPING=y`, `TCSUPPORT_GPON_DOWNSTREAM_MAPPING=y`.
