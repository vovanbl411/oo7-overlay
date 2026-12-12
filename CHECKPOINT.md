# Current state / Текущее состояние

## Accepted package and source / Принятый пакет и источник

- Stable GitHub release: [`0.7.3`](https://github.com/linux-credentials/oo7/releases/tag/0.7.3), commit [`5cbd7a60afd8bd73063b98e553d908205cdc14a2`](https://github.com/linux-credentials/oo7/commit/5cbd7a60afd8bd73063b98e553d908205cdc14a2). Release has no uploaded assets; the generated source archive for the tag was compared against the archive for the commit after extraction.
- `oo7-0.7.3.tar.gz` SHA-256: `d9b17f6e6d9b546d63c8df8d2179be9e69bcc87f0aba055556c9269944883403`.
- `Cargo.lock` SHA-256: `020d08b4c7ffbf1f302af6729e209f5345a8d52a1f34f51412b92c7e0976a282`. 212 crates.io entries, no Git dependencies. `CRATES` matches the lock exactly; all crate SHA-256s match Cargo.lock. All 213 Manifest sizes, BLAKE2B and SHA512 digests verified against the staged distfiles. Native `pkgdev manifest` reproduced the accepted Manifest byte-for-byte and removed an obsolete test entry in a disposable checkout.

## Package validation / Проверка пакета

- Native Gentoo amd64/glibc, Portage 3.0.83, Gentoo tree timestamp `Fri, 11 Dec 2026 20:45:00 +0000`, profile `default/linux/amd64/23.0/systemd`, Rust 1.99.0, Meson 1.12.1. Disposable Portage configuration and build directories; read-only system/toolchain and installed package database, with a separate user home and no access to the active session. Offline phases ran as UID 1000 in a separate network namespace with only loopback.
- `emerge --pretend --verbose`: exit 0 for `pam portal systemd test -debug` and for `-pam -portal -systemd -test -debug`, with build dependencies already installed. No merge. A separate disposable target root with USE settings scoped to oo7 also resolved both configurations.
- `pkgcheck scan --profile default/linux/amd64/23.0 --exit` (pkgcheck 0.10.50): exit 0. Non-blocking `UnknownCategoryDirs` warning for `docs/` and `tests/`; no package findings. Workflow and shell syntax checked locally. GitHub CI for the reviewed automation revision is recorded below.
- `ebuild … install` with `USE="pam portal systemd test -debug"` and `FEATURES=test`: offline compile and tests completed. The first staging install hit an unmapped default owner in `dobin`; rerunning install with `PORTAGE_INST_UID`/`PORTAGE_INST_GID` set to the current user/group returned exit 0 without changing the ebuild. `Cargo.lock` was byte-identical after the build.
- Upstream native-crypto client, daemon, KWallet parser and PAM suites: **322 passed, 0 failed, 4 ignored** (2 upstream docs tests and 2 privileged PAM tests). Client/daemon D-Bus tests used peer-to-peer Unix sockets; unprivileged PAM tests used temporary PAM configuration. The privileged PAM cases require root-capable bubblewrap and were not enabled. The OpenSSL test variant is not the packaged backend.
- The 32 staged files and symlinks do not intersect with the installed GNOME Keyring 50.0 inventory, including normalized merged-/usr parent paths. The PAM module path matches Gentoo PAM, the compiled helper path is `/usr/libexec/oo7-daemon-login`, and the PAM entry points, systemd `ExecStart` paths and alias targets were checked. No PAM configuration, systemd enablement symlinks, or D-Bus activation file for `org.freedesktop.secrets` in the image. The `dbus-org.freedesktop.secrets.service` symlink below is a systemd user-unit alias, not a D-Bus activation file.

## Install image / Установочный образ (`pam portal systemd`)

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

## Release automation / Автоматизация релизов

- Discover → Prepare → Publish is implemented and reviewed. Initial automation: [`0c308cb`](https://github.com/vovanbl411/oo7-overlay/commit/0c308cb). Corrective commit: [`2738930`](https://github.com/vovanbl411/oo7-overlay/commit/273893002b0110e157e2e1138012a21ed8da5dde5c6d1cc9986db225cb6bed4c), which makes the test fixture select the current ebuild rather than a fixed version. The accepted package files are unchanged.
- [GitHub CI run 48916498078](https://github.com/vovanbl411/oo7-overlay/actions/runs/48916498078) passed **Gentoo metadata checks** on the exact corrective revision. The 39-test suite covers discovery and dry-run, first and subsequent rotations, crate and Manifest integrity, handoff and Publish retries with disposable Git remotes. Local read-only discovery found the accepted release up to date; candidate preparation and publication used fixtures with production guards intact.

## Stage 3 — Isolated runtime integration / Изолированная интеграция

**2026-12-12: PASS WITH LIMITATIONS. Production migration: ON HOLD.** GNOME Keyring remains the active Secret Service provider. Production secrets, PAM, portal settings and package sets were not changed; oo7 was not installed on the workstation.

- **GPKG:** `app-crypt/oo7-0.7.3-1::oo7-overlay`, built on `gentoo-builder-01` with `USE="pam portal systemd -debug -test"`. Verified the binhost index and GPKG integrity, repository, USE, amd64 ABI and `x86-64-v3` target. Binary-only pretend selected build ID `1` with `binpkg-respect-use=y` under the existing workstation policy.
- **Runtime:** Used the extracted GPKG in unprivileged bubblewrap with a private D-Bus session and disposable data. Explicit daemon startup outside GNOME and ownership of `org.freedesktop.secrets` passed. Verified encrypted storage, libsecret store/read/delete, `oo7-cli` lookup, persistence across restart, lock and manual CLI unlock.
- **Migration and rollback:** A password-protected test GNOME Keyring `Login` collection migrated on unlock. The `default` alias still pointed to `Login`, the migrated secret was readable, and the original keyring file was byte-identical. Switching back to GNOME Keyring in the sandbox restored access via the original alias. A separate collection named `Default` was not tested.
- **Secret portal:** The isolated `xdg-desktop-portal` selected the GNOME Keyring backend before migration and `oo7-portal` after it. With an explicit `token` on the oo7 request, the headless native client received the same 64-byte application secret as before migration, verified byte-for-byte. The target graphical and Flatpak sessions were not tested.

### Open integration issues

| Issue | Status / observation | Resume condition |
|-------|----------------------|------------------|
| [oo7 #603](https://github.com/linux-credentials/oo7/issues/603) | No D-Bus autoactivation in the isolated oo7 session (`ServiceUnknown`); explicit startup works | Verify the shipped systemd user unit and its activation in the target session |
| [oo7 #614](https://github.com/linux-credentials/oo7/issues/614) | `SearchItems` returns empty unlocked and locked lists for a locked collection; libsecret does not prompt | Upstream fix or a separately accepted decision to use manual unlock |
| [oo7 #712](https://github.com/linux-credentials/oo7/issues/712) / [#737](https://github.com/linux-credentials/oo7/issues/737) | Secret portal request without `token` fails (`Response=2`, `missing field token`) | Stable oo7 release shipping the fix from ashpd 0.14.3 or later |
| [oo7 #721](https://github.com/linux-credentials/oo7/issues/721) | Late PAM socket scenario not yet verified with greetd | Verify PAM and cold login through greetd |

The portal fix is in [ashpd 0.14.3](https://github.com/bilelmoussaoui/ashpd/releases/tag/0.14.3); the tested stable oo7 0.7.3 uses ashpd 0.14.2. A new release is not evidence that #614 or #721 is resolved.

### Next step

When a suitable stable upstream release is available, accept the update under the [Gentoo Overlay Standard v0.5](https://github.com/vovanbl411/gentoo-overlay-standard/blob/5a471980b05a351bf57b7b60e6ebf0b2a8aa46c8/STANDARD.md), build a new GPKG, and rerun the affected regression tests. Verify migration of the `Default` collection and Secret portal behavior in the target graphical and Flatpak sessions. Accept systemd activation, PAM and cold login through greetd separately before reassessing production migration. Do not repeat unaffected checks without a technical reason.

## Pending acceptance / Оставшаяся приёмка

- The owner still needs to verify repository protection, required CI, Actions permission to create Draft PRs, and manual merge settings. Validate **Release watcher** on `main` in GitHub Actions, including a manual dry-run and the scheduled Discover run. A local discovery result does not verify either hosted trigger.
- The first real **Prepare** in the pinned environment and **Publish** with GitHub artifact transfer and a Draft PR are still pending. On the first eligible update, verify CI on the exact PR head (approve workflow execution if required), offline compilation, upstream tests and the installation image before merging. Resolver success alone is not acceptance.
