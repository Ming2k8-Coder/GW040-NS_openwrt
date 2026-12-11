# GW040-NS GPON/XPON Hardware Register & Hook Map

Extracted automatically from Ghidra decompiled C pseudocode (`extracted/decompiled/*.c`).

## `phy_ko.c` (399 named functions)

- **MMIO Registers (96 unique):**
  `0x1faf300c`, `0x1faf3028`, `0x1faf4100`, `0x1faf4110`, `0x1faf4120`, `0x1faf4124`, `0x1faf412c`, `0x1faf4130`, `0x1faf4134`, `0x1faf413c`, `0x1faf415c`, `0x1faf4200`, `0x1faf4204`, `0x1faf4214`, `0x1faf4244`, `0x1faf4248`, `0x1faf424c`, `0x1faf4304`, `0x1faf433c`, `0x1faf4344`, `0x1faf4530`, `0x1faf4600`, `0x1faf4608`, `0x1faf4614`, `0x1faf4620`, `0x1faf4710`, `0x1faf4800`, `0x1faf4804`, `0x1faf4808`, `0x1faf480c`, `0x1faf4810`, `0x1fbf0300`, `0xbfaf0104`, `0xbfaf0108`, `0xbfaf010c`, `0xbfaf0110`, `0xbfaf0114`, `0xbfaf0118`, `0xbfaf011c`, `0xbfaf0124`, ... (+56 more)
- **ECNT Hooks (`__ECNT_HOOK(group, id)`):** `(0x19, 0)`
- **Proc/Debug Entries:** `MAC set xpon_mode=%d, do nothing\n`, `[%lu0ms][%s:%d] error input : gpon_gsync_prot. \n`, `[%lu0ms][%s:%d] error input : gpon_m1_lmt. \n`, `[%lu0ms][%s:%d] error input : gpon_m2_lmt. \n`, `\ncreate los_proc proc fail.`, `pon_phy`, `pon_phy_init`, `pon_phy_status`, `tc3162/los_status`, `xpon_phy`, `xpon_phy %s\r\n`

## `xpon_ko.c` (667 named functions)

- **MMIO Registers (7 unique):**
  `0xbfaf0144`, `0xbfb00834`, `0xbfb51514`, `0xbfb51890`, `0xbfb57130`, `0xbfb57134`, `0xbfb59640`
- **ECNT Hooks (`__ECNT_HOOK(group, id)`):** `(0x11, 0)`, `(0x12, 0)`, `(0x13, 0)`, `(0x1a, 0)`, `(0x1b, 0)`, `(0x24, 0)`, `(0x36, 0)`, `(0x3b, 0)`
- **Proc/Debug Entries:** `%d:ONU activation failed. The gpon tx packet is %llu.\n`, `%d:ONU activation successful. The gpon tx packet is %llu.\n`, `%s:%d call gpon disable.\n`, `%s:%d trafficup_dbg:[%s] [%d] gpon_traffic_status = %d!\n`, `&gpPonSysData->xpon_daemon.wq`, `@%s>>%d--xpon_daemon init failed\n`, `Error: can\'t allocate buffer for xpon_regs_p.\n`, `Finish to test the gpon ONU connection.\n`, `Finish to test the gpon ONU hotplug connection.\n`, `SW call xpon_dying_gasp_interrupt \n`, `[%lu0ms]After gponDevSetNewTod: sec = %x, nanosec = %x\n`, `[%lu0ms]Before gponDevSetNewTod sec = %x, nanosec = %x\n`, `[%lu0ms]GPON IRQ: gpon detect los lof.\n`, `[%lu0ms]GPON IRQ: gpon detect phy ready.\n`, `[%lu0ms]gpon isr clear dying gasp status\n`

## `xpon_int_ko.c` (14 named functions)

- **ECNT Hooks (`__ECNT_HOOK(group, id)`):** `(0x19, 0)`
- **Proc/Debug Entries:** `xpon irq initialization failed\n`, `xpon_isr`

## `gpon_flow_ko.c` (149 named functions)

- **Proc/Debug Entries:** `%s [%d]: gpon_pkt_downstream_ani Fail\r\n`, `%s [%d]: gpon_pkt_handle_after_fwd_done Fail\r\n`, `%s [%d]: gpon_pkt_init_fwd_info Fail\r\n`, `%s [%d]: gpon_pkt_upstream_ani Fail\r\n`, `%s [%d]: gpon_pkt_upstream_uni Fail\r\n`, `ERROR!Create proc directory gpon_flow fail!`, `ERROR!Create proc entry debug fail!`, `ERROR!gpon_flow_ioctl_init,create chrdev gpon_flow fail\n`, `Enter gpon_flow_init_me_map classId=%d greater %d\n`, `[%s][%d] gpon_hash_destroy_table Fail\n`, `[%s][%d] gpon_hash_inflate_table Fail\n`, `[%s][%d]: gpon_flow_me_general_update fail,index = %d.\n`, `[%s][%d]: gpon_queue_mapping_hook invalid!\n`, `change gpon flow switch from [%s] to [%s]\n`, `gpon flow is [%s]!\n`

## `xponmap_ko.c` (117 named functions)

- **ECNT Hooks (`__ECNT_HOOK(group, id)`):** `(0x1b, 0)`
- **Proc/Debug Entries:** `/dev/xponmap`, `\r\n Not do gpon downstream mapping option\n`, `gpon_ds_mapping_assign_queue`, `gpon_mapping_hook:\n`, `gponmap`, `gponmap/gponmap_debug`, `gponmap_ioctl: cmd = %x!\n`, `xponmap`, `xponmap: can\'t get major %d\n`

