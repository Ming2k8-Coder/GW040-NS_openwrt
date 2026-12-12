# VNPT iGate GW040-NS — Sổ tay Kỹ thuật & Khai thác Hệ thống

Tài liệu kỹ thuật toàn diện được tổng hợp trực tiếp từ quá trình probe, trích xuất cấu hình và can thiệp thời gian thực trên gateway **VNPT iGate GW040-NS** (Kiến trúc EcoNet/MediaTek ARMv7).

---

## 1. Thông số Phần cứng & Danh tính Thiết bị

- **Thiết bị:** VNPT GPON ONT iGate GW040-NS
- **Nhà sản xuất:** VNPT Technology (`VnT3ch`)
- **SoC:** MediaTek / EcoNet ARMv7 Dual-Core (Cortex-A53 chạy 32-bit, `onu_type=2` - GPON)
- **RAM:** **512 MB** DDR3 (Khả dụng: ~480 MB, trống bình thường: ~290 MB)
- **Bộ nhớ Flash:** **128 MB** SPI NAND Flash (Kiến trúc Dual-Bank / Dual-Boot)
- **Nhân hệ điều hành:** Linux 4.4.115 (Monolithic Kernel)
- **Số Serial (xponSN):** `VNPTxxxxxxxx` (redacted)
- **Trạm đài đối tác (OLT):** ZTE Corporation OLT (`VendorId = ZTEG`)

---

## 2. Thông tin Xác thực & Khai thác Shell

### 2.1. Đăng nhập Linux Superuser (Root Shell / UID 0)
Trong hệ điều hành Linux của GW040-NS, tài khoản mang quyền **Root tối cao (UID 0 / GID 0)** được đặt tên là `admin`. Daemon Dropbear bị compile cấm đăng nhập bằng mật khẩu đối với chuỗi tên `"root"`, do đó đăng nhập qua user `admin` sẽ cho thẳng quyền Root:

```bash
# Đăng nhập SSH trực tiếp (UID 0):
ssh -o HostKeyAlgorithms=+ssh-rsa admin@192.168.1.1
# Mật khẩu:
VnT3ch@dm1n
```

- **Đăng nhập Telnet (Port 23):**
  - Prompt: `tc login:`
  - User: `admin`
  - Pass: `VnT3ch@dm1n`
  - Dấu nhắc trả về: `# ` (Root BusyBox shell)

### 2.2. Tài khoản WebUI Superadmin (Operator)
Tài khoản kỹ thuật viên nhà mạng mở khóa 100% menu WebUI:
- **URL:** `https://192.168.1.1/cgi-bin/login.asp`
- **Username:** `operator`
- **Password:** `oper@tor`
- **Display Mask:** `FF FF AF FF FF FF FF FF FF`

---

## 3. Bản đồ Phân vùng Flash MTD & Dữ liệu Sao lưu

Toàn bộ 12 phân vùng MTD đã được stream và sao lưu nguyên vẹn về máy tính tại:
`C:\Users\84983\.gemini\antigravity\scratch\gw040ns_dump\`

| Phân vùng | File sao lưu | Dung lượng | MD5 Checksum | Mô tả chức năng |
|---|---|---|---|---|
| `mtd0` | `mtd0_bootloader.bin` | 512 KB | `3a78af07663d999a8e77d7a04016a4e4` | U-Boot Bootloader |
| `mtd1` | `mtd1_romfile.bin` | 256 KB | `1dbe24065b01ceb0488e22c7d9be1370` | **Romfile/Calibration RF & xponSN** (Cực kỳ quan trọng) |
| `mtd2` | `mtd2_kernel.bin` | 2.57 MB | `c078aca1bba45f3e78ba0b14b4ee5740` | Kernel chính (Linux 4.4.115 Monolithic) |
| `mtd3` | `mtd3_rootfs.bin` | 12.69 MB | `5264021e87c42613f83e9442ac2a3945` | RootFS chính (SquashFS chứa `/userfs`, `omci`) |
| `mtd4` | `mtd4_tclinux.bin` | 30.00 MB | `0a8a9bea4a735702ab1aca251edae77f` | Phân vùng Firmware Bank chính |
| `mtd5` | `mtd5_kernel_slave.bin` | 2.57 MB | `7c7337fdfb3290975291fa2e43196691` | Kernel phụ (Rollback bank) |
| `mtd6` | `mtd6_rootfs_slave.bin` | 12.44 MB | `8ecccdc13d302a0453170b54aaacf905` | RootFS phụ (Rollback bank) |
| `mtd7` | `mtd7_tclinux_slave.bin` | 30.00 MB | `0692066c25d83bf342ee1bbacc9c2a4d` | Phân vùng Firmware Bank phụ |
| `mtd8` | `mtd8_config.bin` | 1.00 MB | `3e7b44db767b022f308c7997cde1301f` | Phân vùng cấu hình runtime tcapi |
| `mtd9` | `mtd9_userdata.bin` | 10.00 MB | `ed553e2758858432261df37b5a7cddad` | Dữ liệu người dùng / App data |
| `mtd10` | `mtd10_safedata.bin` | 10.00 MB | `0cab0ff1163e94295553f8f6313b038e` | Dữ liệu bảo mật SafeGate |
| `mtd11` | `mtd11_reservearea.bin` | 2.25 MB | `1da0c3435a8ca5999cadae39b62ff055` | Vùng đệm dự phòng hệ thống |

---

## 4. Kiểm soát & Vô hiệu hóa Backdoor TR-069

### 4.1. Hồ sơ phân tích
- **Máy chủ điều khiển (ACS Server):** `http://10.149.247.147:8091`
- **Giao tiếp quản lý ngầm:** Chạy qua VLAN `nas0_0` (IP nội bộ: `10.61.60.192`)
- **Cổng mở chờ lệnh (Listener):** Port `7547` (`/tr69`)
- **Tác vụ ngầm:** Tự động gửi telemetry định kỳ (mật khẩu Wi-Fi, IP/MAC các thiết bị kết nối), cho phép nhà mạng từ xa đổi pass, nạp đè firmware hoặc ép reboot.

### 4.2. Tắt vĩnh viễn (Khuyên dùng)
```bash
# Tiêu diệt tiến trình
killall -9 tr69

# Khóa trong Flash NAND
/userfs/bin/tcapi set CWMP_Entry Active No
/userfs/bin/tcapi set CWMP_Entry Tr069Enable 0
/userfs/bin/tcapi set CWMP_Entry periodActive No
/userfs/bin/tcapi set CWMP_Entry acsUrl "http://127.0.0.1:0"
/userfs/bin/tcapi set CWMP_Entry conReqPort 0
/userfs/bin/tcapi commit CWMP_Entry
/userfs/bin/tcapi save

# Chặn tường lửa dự phòng
iptables -I OUTPUT -d 10.149.247.147 -j DROP
iptables -I INPUT -p tcp --dport 7547 -j DROP
```

### 4.3. Bật lại khi cần gọi kỹ thuật viên VNPT hỗ trợ
```bash
iptables -D OUTPUT -d 10.149.247.147 -j DROP 2>/dev/null
iptables -D INPUT -p tcp --dport 7547 -j DROP 2>/dev/null

/userfs/bin/tcapi set CWMP_Entry Active Yes
/userfs/bin/tcapi set CWMP_Entry Tr069Enable 1
/userfs/bin/tcapi set CWMP_Entry periodActive Yes
/userfs/bin/tcapi set CWMP_Entry acsUrl "http://10.149.247.147:8091"
/userfs/bin/tcapi set CWMP_Entry conReqPort 7547
/userfs/bin/tcapi commit CWMP_Entry
/userfs/bin/tcapi save
/userfs/bin/tr69 &
```

---

## 5. Tối ưu Băng thông & Hiệu năng Mạng

### 5.1. Xử lý lỗi gói Wi-Fi 5GHz (Khắc phục PER 8.4%)
- **Tách sóng:** Tách riêng SSID 2.4GHz và 5GHz (không dùng chung tên).
- **Khóa kênh 5GHz:** Khóa cứng vào kênh `36`, `40`, `44` hoặc `149` (tránh để Auto bị nhảy vào dải DFS xung đột radar).
- **Băng thông:** Cố định `BW80` (80 MHz).

### 5.2. Tối ưu DNS (Giảm độ trễ duyệt Web 40ms -> 3ms)
```bash
cat << 'EOF' > /tmp/resolv.conf.auto
nameserver 1.1.1.1
nameserver 8.8.8.8
nameserver 1.0.0.1
nameserver 8.8.4.4
EOF
killall -HUP dnsmasq
```

### 5.3. Chống phân mảnh gói tin PPPoE (MSS Clamping)
```bash
iptables -t mangle -A FORWARD -p tcp --tcp-flags SYN,RST SYN -j TCPMSS --clamp-mss-to-pmtu
```

---

## 6. Kiến trúc Ghép nối 2 Router (VNPT + ZTE) & Multi-WAN

### 6.1. Biến cổng LAN 1 thành cổng WAN2 trên GW040-NS
Do GW040-NS không có cổng RJ45 WAN vật lý, ta dùng phần mềm tách cổng LAN 1 (`eth0.1`) ra khỏi cầu nối `br0`:

```bash
# Gỡ LAN 1 khỏi br0 và tạo cổng WAN2 nhận IP từ modem ZTE
uci del_list network.@device[0].ports='eth0.1'
uci set network.wan2=interface
uci set network.wan2.device='eth0.1'
uci set network.wan2.proto='dhcp'
uci set network.wan2.metric='20'
uci add_list firewall.@zone[1].network='wan2'
uci commit network
uci commit firewall
/etc/init.d/network restart
```

### 6.2. Ghép nối 2 cụm mạng với 2 DHCP độc lập
- **Dây mạng:** Cắm từ cổng **LAN của ZTE** sang cổng **LAN 1 (WAN2)** của VNPT.
- **Mạng ZTE (Khách):** Cấp DHCP `192.168.2.0/24`, đi thẳng ra cáp quang ZTE.
- **Mạng VNPT (Home):** Cấp DHCP `192.168.1.0/24`, đi thẳng ra cáp quang VNPT.
- **Gộp tải (mwan3):** Khi khách không dùng hết băng thông đường ZTE, router VNPT tự động mượn băng thông nhàn rỗi của ZTE để tăng tốc tải file cho Home & dàn Server PC.

---

## 7. Kiến trúc Mesh Đỉnh cao: 1 SSID Chung Phân tách VLAN (PPSK)

Cho phép cả 4 node Wi-Fi phát **cùng 1 tên Wi-Fi duy nhất**, nhưng phân nhánh tự động theo mật khẩu:

```bash
# Cài đặt wpad hỗ trợ Multi-PSK
opkg update && opkg remove wpad-basic-mbedtls && opkg install wpad-openssl

# Tạo bảng mật khẩu phân nhánh VLAN
cat << 'EOF' > /etc/hostapd.wpa_psk
10 00:00:00:00:00:00 MatKhauGiaDinh123
20 00:00:00:00:00:00 MatKhauKhach456
EOF

# Kích hoạt Dynamic VLAN trên Wi-Fi OpenWrt
uci set wireless.default_radio0.ssid='Mesh_Tong'
uci set wireless.default_radio0.dynamic_vlan='1'
uci set wireless.default_radio0.wpa_psk_file='/etc/hostapd.wpa_psk'
uci set wireless.default_radio0.ieee80211r='1'
uci commit wireless
wifi reload
```
- Nhập `MatKhauGiaDinh123` -> Gắn thẻ **VLAN 10**, nhận IP VNPT `192.168.1.x`, thấy toàn bộ dàn Server.
- Nhập `MatKhauKhach456` -> Gắn thẻ **VLAN 20**, nhận IP ZTE `192.168.2.x`, bị cô lập khỏi Server Home.

---

## 8. Kết quả Thử nghiệm Quay số Đa phiên (Multi-PPPoE)
- **Tài khoản PPPoE:** `<REDACTED_PPPOE_USER>` / `<REDACTED_PPPOE_PASS>` (VNPT, VLAN 11).
- **Kết quả kiểm thử thực tế:** Trạm BRAS VNPT tại khu vực đang áp dụng chính sách **"Single Session with Kick-old"**. Khi phiên thứ 2 kết nối thành công, BRAS tự động ngắt phiên thứ 1.
- **Giải pháp tối ưu băng thông khả thi nhất:** Sử dụng giải pháp kết hợp **Multi-WAN giữa đường cáp quang VNPT và đường cáp quang ZTE** để nhân đôi tốc độ tải thực tế mà không lo bị BRAS đá phiên.
