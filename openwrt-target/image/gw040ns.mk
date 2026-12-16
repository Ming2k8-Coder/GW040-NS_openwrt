# SPDX-License-Identifier: GPL-2.0-or-later

define Device/vnpt_gw040-ns
  DEVICE_VENDOR := VNPT
  DEVICE_MODEL := iGate GW040-NS
  DEVICE_DTS := en7523-vnpt-gw040ns
  SUPPORTED_DEVICES := vnpt,gw040-ns
  DEVICE_PACKAGES := kmod-mt7915e kmod-mt7916-firmware
  DEVICE_DESCRIPTION := Build firmware images for VNPT iGate GW040-NS (Airoha EN7523).
endef
TARGET_DEVICES += vnpt_gw040-ns
