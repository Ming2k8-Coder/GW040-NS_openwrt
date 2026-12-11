# SPDX-License-Identifier: GPL-2.0-or-later

define Device/vnpt_gw040-ns
  DEVICE_VENDOR := VNPT
  DEVICE_MODEL := iGate GW040-NS
  DEVICE_DTS := en7523-vnpt-gw040ns
  KERNEL_LOADADDR := 0x80088000
  KERNEL := kernel-bin | lzma | fit lzma $$(KDIR)/image-$$(DEVICE_DTS).dtb
  IMAGES := initramfs-kernel.bin sysupgrade.bin
  IMAGE/sysupgrade.bin := append-kernel | pad-to 128k | append-rootfs | pad-rootfs | append-metadata
  DEVICE_PACKAGES := kmod-mt7915e kmod-mt7916-firmware wpad-openssl luci
endef
TARGET_DEVICES += vnpt_gw040-ns
