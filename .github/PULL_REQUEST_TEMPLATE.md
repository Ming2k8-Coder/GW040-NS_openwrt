## Summary

<!-- Briefly describe what this PR changes and why. -->

## Type of Change

- [ ] Device Tree / Board Support (`openwrt-target/`)
- [ ] Seed Config / Build System (`seed/`, `apply.sh`, `.github/`)
- [ ] Documentation (`docs/`, `README.md`, `BUILD.md`)
- [ ] Reverse-Engineering / Device Tooling (`scripts/`)

## Verification

- [ ] `shellcheck -e SC1091` passes on modified shell scripts
- [ ] `python3 -m py_compile` passes on modified Python scripts
- [ ] `make -C openwrt-target/src` compiles cleanly with `-Wall -Wextra -Werror` (if C code modified)
- [ ] No personal identifiers (`xponSN`, MACs, credentials, local user paths) committed
- [ ] Tested on hardware (attach sanitized UART bootlog below if applicable)
