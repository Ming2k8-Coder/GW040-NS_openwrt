# SPDX-License-Identifier: GPL-2.0-or-later

CC ?= gcc
CFLAGS ?= -Wall -Wextra -O2

.PHONY: all clean

all: ecnt_ponctl

ecnt_ponctl: ecnt_ponctl.c ../include/ecnt_pon_ioctl.h
	$(CC) $(CFLAGS) -o $@ $<

clean:
	rm -f ecnt_ponctl
