# SPDX-License-Identifier: GPL-2.0-or-later

CC ?= gcc
CFLAGS ?= -Wall -Wextra -O2

.PHONY: all clean

all: ecnt_ponctl omci-agent

ecnt_ponctl: ecnt_ponctl.c ../include/ecnt_pon_ioctl.h
	$(CC) $(CFLAGS) -o $@ $<

omci-agent: omci_agent.c ../include/ecnt_pon_ioctl.h
	$(CC) $(CFLAGS) -o $@ $<

clean:
	rm -f ecnt_ponctl omci-agent
