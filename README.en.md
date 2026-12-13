# oo7 for Gentoo

[Русский](README.md)

The overlay provides `app-crypt/oo7`, a Freedesktop Secret Service daemon, XDG Secret portal backend and command-line client. It uses upstream's native Rust crypto backend. Git/Cargo credential helpers and OpenRC integration are not packaged. [Package files](app-crypt/oo7/) · [Upstream](https://github.com/linux-credentials/oo7)

<!-- oo7-versions:start -->
| Package | Purpose |
| --- | --- |
| `app-crypt/oo7-0.7.3` | Current stable release |
<!-- oo7-versions:end -->

## Repository and synchronization

Use the following instructions only in an isolated Gentoo test environment, not on the active system. As administrator of that environment, create `/etc/portage/repos.conf/oo7-overlay.conf`:

```ini
[oo7-overlay]
location = /var/db/repos/oo7-overlay
sync-type = git
sync-uri = https://github.com/vovanbl411/oo7-overlay.git
auto-sync = yes
```

Keep the main Gentoo repository configured: its eclasses and profiles are required. Run as administrator:

```sh
emaint sync -r oo7-overlay
```

`-r` selects this repository only. Portage clones into `location` on the first sync and updates the local tree on subsequent runs. `auto-sync = yes` includes the overlay in general synchronization. Synchronizing updates the repository tree, not installed packages. [Overlay configuration](metadata/layout.conf)

## Installation and KEYWORDS

The ebuild is keyworded `~amd64` (testing). If your profile accepts only stable packages, add the following entry as administrator to `/etc/portage/package.accept_keywords`, or to a file named `oo7` inside that directory:

```text
app-crypt/oo7::oo7-overlay ~amd64
```

This applies only to oo7 from this overlay; it does not add support for other architectures. Inspect the plan, then install as administrator:

```sh
emerge -pv app-crypt/oo7::oo7-overlay
emerge --ask app-crypt/oo7::oo7-overlay
```

`-p` shows the plan without installing; `-v` shows details including USE flags. `::oo7-overlay` selects the package source. Verify the version, repository, USE and dependencies. After confirmation, Portage installs the package and planned dependencies; an explicit installation may add it to world.

Installation always adds `oo7-daemon`, `oo7-daemon-login` and `oo7-cli`. It does not replace GNOME Keyring, switch ownership of `org.freedesktop.secrets`, add a D-Bus activation file for that name, or configure PAM, portal selection or the session. Do not start oo7 alongside the active Secret Service. Production integration, provider switching, PAM configuration, portal selection and secret migration are not accepted yet. Keep installation and runtime testing isolated, using disposable data for runtime tests. Upstream KWallet import support does not initiate a migration.

## USE flags and requirements

Only `pam` is explicitly enabled by default (`+pam`) in the ebuild; actual settings depend on your profile and Portage configuration. The build uses Rust, Meson and gettext.

| USE flag | Purpose and requirements |
| --- | --- |
| `pam` | Adds `pam_oo7.so` in Gentoo's PAM module directory; requires `sys-libs/pam`. The login helper is in `/usr/libexec`. No PAM configuration is installed. |
| `systemd` | Adds the daemon user unit and systemd D-Bus alias; requires `sys-apps/systemd`. Does not enable the unit. |
| `portal` | Adds `oo7-portal`, its backend descriptor and D-Bus service. Requires `systemd` and `sys-apps/xdg-desktop-portal`. A desktop may select the installed backend according to its portal rules, so test only in isolation. |
| `test` | Allows Portage to run the packaged upstream tests with `FEATURES=test`. Includes PAM tests if `pam` is enabled; this combination requires PAM ≥ 1.4.0 at build time. |
| `debug` | Selects development builds through the inherited eclasses. |

For portal testing, add the following as administrator to `/etc/portage/package.use` or its `oo7` file. Check both flags in the next plan:

```text
app-crypt/oo7::oo7-overlay portal systemd
```

[USE metadata](app-crypt/oo7/metadata.xml) · [Accepted ebuilds](app-crypt/oo7/)

## Update and rollback

After synchronization, repeat `emerge -pv` to inspect the version, USE and dependencies. In the test environment, run as administrator:

```sh
emerge --ask --update --newuse app-crypt/oo7::oo7-overlay
```

`--update` selects updates, `--newuse` accounts for USE changes, and `--ask` requests confirmation. This may update dependencies and rebuild the package.

The overlay retains the current accepted ebuild and its immediate predecessor. There is no fallback ebuild until the first accepted update. Once a fallback exists, replace `<version>` with the previous version from the synchronized [package directory](app-crypt/oo7/). Inspect the plan before running the second command as administrator:

```sh
emerge -pv '=app-crypt/oo7-<version>::oo7-overlay'
emerge --ask --oneshot '=app-crypt/oo7-<version>::oo7-overlay'
```

`=` selects the exact version; `--oneshot` does not add the rollback atom to world. The package uses one slot, so this replaces the installed version. A subsequent ordinary update may select the newer release again.

Rollback depends on the ebuild, distfiles and compatible dependencies. It changes the package, not secrets, configuration or migration state. Storage compatibility between versions is not guaranteed. Verify the rollback separately with disposable data.

## Checks and maintenance

The overlay follows [Gentoo Overlay Standard v0.6](https://github.com/vovanbl411/gentoo-overlay-standard/blob/6873ecfe3765c95a1d258d8f0f32f8048b2b50b2/STANDARD.md). Discover → Prepare → Publish opens a Draft PR for an official stable release without merging it. Individual crates.io distfiles are verified against upstream's unchanged `Cargo.lock`.

- [Automation](docs/AUTOMATION.en.md)
- [CI and security](docs/CI_AND_SECURITY.en.md)
- [Verified state](CHECKPOINT.md)

CI does not perform offline compilation, upstream tests or runtime acceptance.
