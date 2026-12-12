# Stage 2 — app-crypt/oo7 0.7.3

## Источник / Source

- Stable GitHub release: [`0.7.3`](https://github.com/linux-credentials/oo7/releases/tag/0.7.3), commit [`5cbd7a60afd8bd73063b98e553d908205cdc14a2`](https://github.com/linux-credentials/oo7/commit/5cbd7a60afd8bd73063b98e553d908205cdc14a2). Release has no uploaded assets; the generated source archive for the tag was compared against the archive for the commit after extraction.
- `oo7-0.7.3.tar.gz` SHA-256: `d9b17f6e6d9b546d63c8df8d2179be9e69bcc87f0aba055556c9269944883403`.
- `Cargo.lock` SHA-256: `020d08b4c7ffbf1f302af6729e209f5345a8d52a1f34f51412b92c7e0976a282`. 212 crates.io entries, no Git dependencies. `CRATES` matches the lock exactly; all crate SHA-256s match Cargo.lock. All 213 Manifest sizes, BLAKE2B and SHA512 digests verified against the staged distfiles.

## Проверки / Validation

- Native Gentoo amd64/glibc, Portage 3.0.83, Gentoo tree timestamp `Fri, 11 Dec 2026 20:45:00 +0000`, profile `default/linux/amd64/23.0/systemd`, Rust 1.99.0, Meson 1.12.1. Disposable Portage configuration and build directories; read-only system/toolchain and installed package database, with a separate user home and no access to the active session. Offline phases ran as UID 1000 in a separate network namespace with only loopback.
- `emerge --pretend --verbose`: exit 0 for `pam portal systemd test -debug` and for `-pam -portal -systemd -test -debug`, with build dependencies already installed. No merge.
- `pkgcheck scan --profile default/linux/amd64/23.0 --exit` (pkgcheck 0.10.50): exit 0. Non-blocking `UnknownCategoryDirs` warning for `docs/`, retained for v0.5 bilingual documentation; no package findings. YAML and ebuild shell syntax checked locally; GitHub CI not run.
- `ebuild … install` with `USE="pam portal systemd test -debug"` and `FEATURES=test`: offline compile and tests completed. The first staging install hit an unmapped default owner in `dobin`; rerunning install with `PORTAGE_INST_UID`/`PORTAGE_INST_GID` set to the current user/group returned exit 0 without changing the ebuild. `Cargo.lock` was byte-identical after the build.
- Upstream native-crypto client, daemon, KWallet parser and PAM suites: **322 passed, 0 failed, 4 ignored** (2 upstream docs tests and 2 privileged PAM tests). Client/daemon D-Bus tests used peer-to-peer Unix sockets; unprivileged PAM tests used temporary PAM configuration. The privileged PAM cases require root-capable bubblewrap and were not enabled. The OpenSSL test variant is not the packaged backend.
- The 32 staged files and symlinks do not intersect with the installed GNOME Keyring 50.0 inventory, including normalized merged-/usr parent paths. The PAM module path matches Gentoo PAM, the compiled helper path is `/usr/libexec/oo7-daemon-login`, and the PAM entry points, systemd `ExecStart` paths and alias targets were checked. No PAM configuration, systemd enablement symlinks, or D-Bus activation file for `org.freedesktop.secrets` in the image. The `dbus-org.freedesktop.secrets.service` symlink below is a systemd user-unit alias, not a D-Bus activation file.

## Install image (`pam portal systemd`)

```text
/lib64/security/pam_oo7.so
/usr/bin/oo7-cli
/usr/lib/systemd/user/dbus-org.freedesktop.impl.portal.desktop.oo7.service -> oo7-portal.service
/usr/lib/systemd/user/dbus-org.freedesktop.secrets.service -> oo7-daemon.service
/usr/lib/systemd/user/oo7-daemon.service
/usr/lib/systemd/user/oo7-portal.service
/usr/libexec/oo7-daemon
/usr/libexec/oo7-daemon-login
/usr/libexec/oo7-portal
/usr/share/applications/oo7-portal.desktop
/usr/share/dbus-1/services/org.freedesktop.impl.portal.desktop.oo7.service
/usr/share/doc/oo7-0.7.3/README.md.bz2
/usr/share/locale/bg/LC_MESSAGES/oo7-daemon.mo
/usr/share/locale/cs/LC_MESSAGES/oo7-daemon.mo
/usr/share/locale/eu/LC_MESSAGES/oo7-daemon.mo
/usr/share/locale/fi/LC_MESSAGES/oo7-daemon.mo
/usr/share/locale/hu/LC_MESSAGES/oo7-daemon.mo
/usr/share/locale/it/LC_MESSAGES/oo7-daemon.mo
/usr/share/locale/ka/LC_MESSAGES/oo7-daemon.mo
/usr/share/locale/kk/LC_MESSAGES/oo7-daemon.mo
/usr/share/locale/nb/LC_MESSAGES/oo7-daemon.mo
/usr/share/locale/nn/LC_MESSAGES/oo7-daemon.mo
/usr/share/locale/pl/LC_MESSAGES/oo7-daemon.mo
/usr/share/locale/pt_BR/LC_MESSAGES/oo7-daemon.mo
/usr/share/locale/ru/LC_MESSAGES/oo7-daemon.mo
/usr/share/locale/sl/LC_MESSAGES/oo7-daemon.mo
/usr/share/locale/sr/LC_MESSAGES/oo7-daemon.mo
/usr/share/locale/sv/LC_MESSAGES/oo7-daemon.mo
/usr/share/locale/tr/LC_MESSAGES/oo7-daemon.mo
/usr/share/locale/uk/LC_MESSAGES/oo7-daemon.mo
/usr/share/locale/zh_CN/LC_MESSAGES/oo7-daemon.mo
/usr/share/xdg-desktop-portal/portals/oo7-portal.portal
```

## Ограничения / Limits

No production install, D-Bus activation, PAM or session changes, or secret migration. A live test session is still needed for provider switching, real login/TTY, libsecret unlock and portal selection; [integration cases](docs/CI_AND_SECURITY.en.md) track #603, #614 and #721. No runtime coexistence claim follows from the static image comparison.

# Stage 3 — Stable-release automation / Автоматизация стабильных релизов

- Implemented locally against `main` at `d5c25f6817d2109507f8e77ee31363b8996705f89bb52eb2bf34ece1b6a798f2`: Discover → Prepare → Publish, Draft PR only. One initial package version; subsequent updates retain the current and previous accepted versions. The existing ebuild, Manifest, package metadata and profiles are unchanged.
- Local validation: 39 unit tests (discovery/dry-run, first and subsequent rotations, crate and Manifest integrity, handoff and publish retries with disposable Git remotes); overlay policy, Bash and workflow lint checks, and pkgcheck 0.10.50 (only `UnknownCategoryDirs` for documentation/tests). Public release discovery found `0.7.3` up to date at the commit above in Stage 2. Compared both official archive trees, verified the exact lockfile, all 212 registry crate checksums and all 213 Manifest entries. Native `pkgdev manifest` reproduced the accepted Manifest and removed an obsolete test entry in a disposable checkout.
- Native Portage pretend checks passed for `0.7.3` with both documented USE configurations, scoped to oo7 in disposable configuration and target root (Gentoo tree timestamp as in Stage 2). The pinned GitHub Prepare environment, artifact transfer and remote publication were not exercised locally; candidate preparation and publication used fixtures with production version and integrity guards intact. No newer real release was available. No additional build or image acceptance was performed; the owner must run those gates and approve PR CI before merging a future candidate. No remote writes.
