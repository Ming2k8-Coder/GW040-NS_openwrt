/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Open-source userspace OMCI / GPON activation daemon for EcoNet EN7523 */

#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

#include "../include/ecnt_pon_ioctl.h"

#define PON_DEV_PATH "/dev/pon"

static volatile sig_atomic_t g_running = 1;

static void handle_sig(int sig)
{
	(void)sig;
	g_running = 0;
}

static int pon_ior_u32(int fd, unsigned long req, uint32_t *out)
{
	return ioctl(fd, req, out);
}

static int pon_iow_u32(int fd, unsigned long req, uint32_t val)
{
	return ioctl(fd, req, &val);
}

int main(int argc, char **argv)
{
	int fd;
	int once = 0;
	uint32_t phy = 0, sf = 0, ploam = 0, gem = 0, tcont = 0;

	if (argc > 1 && strcmp(argv[1], "--once") == 0)
		once = 1;

	signal(SIGINT, handle_sig);
	signal(SIGTERM, handle_sig);

	fd = open(PON_DEV_PATH, O_RDWR);
	if (fd < 0) {
		fprintf(stderr, "omci-agent: cannot open %s: %s\n", PON_DEV_PATH, strerror(errno));
		return 1;
	}

	/* Deassert laser tx-disable and enter O1 initial state */
	pon_iow_u32(fd, ECNT_IF_IOW_0x4F_4, 1);
	pon_iow_u32(fd, ECNT_GPON_IOW_0x04_4, 1);

	while (g_running) {
		if (pon_ior_u32(fd, ECNT_PHY_IOR_0x01_4, &phy) == 0 &&
		    pon_ior_u32(fd, ECNT_GPON_IOR_0x35_4, &sf) == 0 &&
		    pon_ior_u32(fd, ECNT_GPON_IOR_0x49_4, &ploam) == 0) {
			pon_ior_u32(fd, ECNT_GPON_IOR_0x0A_4, &gem);
			pon_ior_u32(fd, ECNT_GPON_IOR_0x11_4, &tcont);
			printf("omci-agent: phy=0x%08x sf=0x%08x ploam=0x%08x gem=0x%08x tcont=0x%08x\n",
			       phy, sf, ploam, gem, tcont);
			fflush(stdout);
		}
		if (once)
			break;
		sleep(2);
	}

	close(fd);
	return 0;
}
