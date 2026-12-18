# SPDX-License-Identifier: GPL-2.0-or-later

include $(TOPDIR)/rules.mk

PKG_NAME:=ecnt_ponctl
PKG_VERSION:=1.0
PKG_RELEASE:=1
PKG_LICENSE:=GPL-2.0-or-later

include $(INCLUDE_DIR)/package.mk

define Package/ecnt_ponctl
  SECTION:=utils
  CATEGORY:=Utilities
  TITLE:=EcoNet EN7523 /dev/pon GPON diagnostic CLI
  DEPENDS:=@TARGET_airoha_en7523||TARGET_econet
endef

define Package/ecnt_ponctl/description
  Minimal userspace utility for querying and controlling the EcoNet EN7523
  /dev/pon GPON/PHY ioctl interface on VNPT iGate GW040-NS.
endef

define Build/Prepare
	mkdir -p $(PKG_BUILD_DIR)/src $(PKG_BUILD_DIR)/include
	$(CP) ./src/* $(PKG_BUILD_DIR)/src/
	$(CP) ./include/* $(PKG_BUILD_DIR)/include/
endef

define Build/Compile
	$(TARGET_CC) $(TARGET_CFLAGS) -Wall -Wextra -I$(PKG_BUILD_DIR)/include \
		-o $(PKG_BUILD_DIR)/ecnt_ponctl $(PKG_BUILD_DIR)/src/ecnt_ponctl.c
	$(TARGET_CC) $(TARGET_CFLAGS) -Wall -Wextra -I$(PKG_BUILD_DIR)/include \
		-o $(PKG_BUILD_DIR)/omci-agent $(PKG_BUILD_DIR)/src/omci_agent.c
endef

define Package/ecnt_ponctl/install
	$(INSTALL_DIR) $(1)/usr/sbin
	$(INSTALL_BIN) $(PKG_BUILD_DIR)/ecnt_ponctl $(1)/usr/sbin/ecnt_ponctl
	$(INSTALL_BIN) $(PKG_BUILD_DIR)/omci-agent $(1)/usr/sbin/omci-agent
endef

$(eval $(call BuildPackage,ecnt_ponctl))
