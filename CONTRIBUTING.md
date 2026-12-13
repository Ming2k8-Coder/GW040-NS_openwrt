# Contributing to GW040-NS_openwrt

Thank you for helping improve OpenWrt support for the **VNPT iGate GW040-NS** (`airoha,en7523`).

## Repository Layout

- `openwrt-target/`: Upstream-targeted OpenWrt board support files (`dts/`, `image/`, `base-files/`, `include/`, `src/`).
- `seed/`: Reference `.config` seed for local builds.
- `docs/`: Hardware documentation, register maps, and upstream PR checklists.
- `scripts/re/`: Reverse-engineering and firmware extraction utilities.
- `scripts/device/`: Live device diagnostic scripts (SSH/Telnet).

## Standards for `openwrt-target/`

1. **SPDX License Headers**: All new files must include an SPDX identifier (`GPL-2.0-or-later` for scripts/Makefiles, `GPL-2.0-only OR BSD-2-Clause` for DTS).
2. **Upstream Cleanliness**:
   - Do not include user-facing packages like `luci` or `wpad-openssl` in `DEVICE_PACKAGES` inside `openwrt-target/image/gw040ns.mk`. Use `seed/gw040ns.config` for local image customization.
   - Follow Linux kernel Device Tree coding style (tabs for indentation, alphabetical node properties where applicable, standard `label` / `function` + `color` LED naming).
3. **Shell Scripts**: All scripts in `apply.sh` and `openwrt-target/base-files/` must be POSIX `sh` compatible and pass `shellcheck`.

## Submitting Changes

1. Fork the repository and create a feature branch.
2. Test `initramfs-kernel.bin` via UART (`115200 8N1`) + TFTP before modifying flash-related code.
3. Run `shellcheck` on any modified shell scripts and `python3 -m py_compile` on Python scripts.
4. Open a Pull Request with a clear description and hardware test results (bootlog snippet if applicable).
