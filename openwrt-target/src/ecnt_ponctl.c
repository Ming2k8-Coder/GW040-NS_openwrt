/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Minimal /dev/pon GPON control & diagnostic utility for EcoNet EN7523 */

#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

#include "../include/ecnt_pon_ioctl.h"

#define PON_DEV_PATH "/dev/pon"

static int parse_u32(const char *arg, uint32_t *out)
{
	char *end = NULL;
	unsigned long v;

	errno = 0;
	v = strtoul(arg, &end, 0);
	if (errno != 0 || end == arg || *end != '\0' || v > UINT32_MAX) {
		fprintf(stderr, "[-] Invalid integer argument: %s\n", arg);
		return -1;
	}
	*out = (uint32_t)v;
	return 0;
}

static int do_ior_u32(int fd, unsigned long req, const char *label)
{
	uint32_t val = 0;

	if (ioctl(fd, req, &val) < 0) {
		fprintf(stderr, "[-] ioctl %s (0x%08lx) failed: %s\n",
			label, req, strerror(errno));
		return -1;
	}
	printf("%-28s: 0x%08x (%u)\n", label, val, val);
	return 0;
}

static int do_iow_u32(int fd, unsigned long req, uint32_t val, const char *label)
{
	if (ioctl(fd, req, &val) < 0) {
		fprintf(stderr, "[-] ioctl %s (0x%08lx, %u) failed: %s\n",
			label, req, val, strerror(errno));
		return -1;
	}
	printf("[+] %s <- 0x%08x (%u)\n", label, val, val);
	return 0;
}

static int do_iow_u8(int fd, unsigned long req, uint8_t val, const char *label)
{
	if (ioctl(fd, req, &val) < 0) {
		fprintf(stderr, "[-] ioctl %s (0x%08lx, %u) failed: %s\n",
			label, req, val, strerror(errno));
		return -1;
	}
	printf("[+] %s <- 0x%02x (%u)\n", label, val, val);
	return 0;
}

static void usage(const char *prog)
{
	fprintf(stderr,
		"Usage: %s <command> [arg]\n"
		"  status          Dump GPON PHY/superframe/response-time/CSR/dying-gasp info\n"
		"  gem-dump        Trigger kernel GEM port table dump\n"
		"  tcont-dump      Trigger kernel T-CONT table dump\n"
		"  csr-dump        Trigger kernel GPON CSR dump\n"
		"  state <0..7>    Set GPON activation state (gpon_act_change_gpon_state)\n"
		"  dying-gasp      Send PLOAM dying gasp\n"
		"  stop-silence    Stop GPON ONU silence timer\n"
		"  sleep-req <0|1> Send PLOAM sleep request\n"
		"  rogue <0|1>     Set rogue ONU state (xmcs_set_rogue_state)\n"
		"  sw-reset        Trigger GPON software reset (gpon_dvt_sw_reset)\n",
		prog);
}

int main(int argc, char **argv)
{
	int fd;
	int rc = 0;

	if (argc < 2) {
		usage(argv[0]);
		return 1;
	}

	fd = open(PON_DEV_PATH, O_RDWR);
	if (fd < 0) {
		fprintf(stderr, "[-] Cannot open %s: %s\n", PON_DEV_PATH, strerror(errno));
		return 1;
	}

	if (strcmp(argv[1], "status") == 0) {
		do_ior_u32(fd, ECNT_PHY_IOR_0x01_4, "PHY_STATUS");
		do_ior_u32(fd, ECNT_PHY_IOR_0x04_4, "PHY_HOOK_STATUS");
		do_ior_u32(fd, ECNT_GPON_IOR_0x34_4, "GPON_RESPONSE_TIME");
		do_ior_u32(fd, ECNT_GPON_IOR_0x35_4, "GPON_SUPERFRAME");
		do_ior_u32(fd, ECNT_GPON_IOR_0x49_4, "GPON_O3O4_PLOAM_CTRL");
		do_ior_u32(fd, ECNT_GPON_IOR_0x4A_4, "GPON_TX_SYNC_OFFSET");
		do_ior_u32(fd, ECNT_GPON_IOR_0x3B_4, "GPON_DYING_GASP_NUM");
		do_ior_u32(fd, ECNT_GPON_IOR_0x3D_4, "GPON_DYING_GASP_MODE");
		do_ior_u32(fd, ECNT_GPON_IOR_0x6A_4, "GPON_DYING_GASP_INTVL");
		do_ior_u32(fd, ECNT_GPON_IOR_0x09_4, "GPON_INT_MASK");
	} else if (strcmp(argv[1], "gem-dump") == 0) {
		rc = do_ior_u32(fd, ECNT_GPON_IOR_0x0A_4, "GPON_DUMP_GEM_INFO");
	} else if (strcmp(argv[1], "tcont-dump") == 0) {
		rc = do_ior_u32(fd, ECNT_GPON_IOR_0x11_4, "GPON_DUMP_TCONT_INFO");
	} else if (strcmp(argv[1], "csr-dump") == 0) {
		rc = do_ior_u32(fd, ECNT_GPON_IOR_0x08_4, "GPON_DUMP_CSR");
	} else if (strcmp(argv[1], "state") == 0 && argc >= 3) {
		uint32_t st = 0;
		rc = parse_u32(argv[2], &st);
		if (rc == 0)
			rc = do_iow_u32(fd, ECNT_GPON_IOW_0x04_4, st, "GPON_SET_STATE");
	} else if (strcmp(argv[1], "dying-gasp") == 0) {
		rc = do_iow_u32(fd, ECNT_GPON_IOW_0x52_4, 1, "PLOAM_DYING_GASP");
	} else if (strcmp(argv[1], "stop-silence") == 0) {
		rc = do_iow_u32(fd, ECNT_IF_IOW_0x4F_4, 1, "GPON_STOP_SILENCE");
	} else if (strcmp(argv[1], "sleep-req") == 0 && argc >= 3) {
		uint32_t mode = 0;
		rc = parse_u32(argv[2], &mode);
		if (rc == 0)
			rc = do_iow_u32(fd, ECNT_GPON_IOW_0x50_4, mode, "PLOAM_SLEEP_REQ");
	} else if (strcmp(argv[1], "rogue") == 0 && argc >= 3) {
		uint32_t val = 0;
		rc = parse_u32(argv[2], &val);
		if (rc == 0)
			rc = do_iow_u8(fd, ECNT_IF_IOW_0x2B_1, (uint8_t)(val != 0), "GPON_ROGUE_STATE");
	} else if (strcmp(argv[1], "sw-reset") == 0) {
		rc = do_iow_u32(fd, ECNT_GPON_IOW_0x4C_4, 1, "GPON_SW_RESET");
	} else {
		usage(argv[0]);
		rc = 1;
	}

	close(fd);
	return rc < 0 ? 1 : 0;
}
