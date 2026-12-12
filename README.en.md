# oo7-overlay

[Русский](README.md)

Gentoo overlay for `app-crypt/oo7` (`~amd64`). It always installs `oo7-daemon`, `oo7-daemon-login`, and `oo7-cli`. It uses upstream's native Rust crypto backend; upstream KWallet import support does not initiate a migration. Git/Cargo credential helpers and OpenRC integration are not packaged.

<!-- oo7-versions:start -->
| Package | Purpose |
| --- | --- |
| `app-crypt/oo7-0.7.3` | Current stable release |
<!-- oo7-versions:end -->

## Setup and installation

For acceptance testing in a separate Gentoo environment only: register the local checkout in `repos.conf` with `[oo7-overlay]`, `location = /path/to/oo7-overlay`, and `masters = gentoo`. Accept `~amd64` for `=app-crypt/oo7-X.Y.Z::oo7-overlay`. Replace `X.Y.Z` with the selected version. `emerge --pretend --verbose =app-crypt/oo7-X.Y.Z::oo7-overlay` shows the plan without installing. In the test environment, `emerge --ask =app-crypt/oo7-X.Y.Z::oo7-overlay` installs the package after confirmation.

| USE | Effect |
| --- | --- |
| `pam` (default) | Installs `pam_oo7.so` in Gentoo's PAM module directory; the helper is in `/usr/libexec`. Does not change PAM configuration. |
| `systemd` | Installs the daemon user unit and upstream systemd D-Bus alias. Does not enable the unit. |
| `portal` (off by default) | Adds `oo7-portal`, its descriptor, and a separate backend D-Bus service. Requires `systemd`. Enable only for testing: the desktop may select the backend after installation according to XDG Desktop Portal rules. |
| `test`, `debug` | Enable Portage tests and debug builds, respectively. |

## Installation is not activation

The package does not switch ownership of `org.freedesktop.secrets`, add a D-Bus activation file for it, or edit PAM, `portals.conf`, or session settings. GNOME Keyring stays installed. Do not start oo7 as Secret Service alongside the active provider; switching and rollback will be tested separately in a test session with dummy data. A successful build does not establish login, unlock, or portal compatibility.

## Maintenance

Release automation follows [Gentoo Overlay Standard v0.5](https://github.com/vovanbl411/gentoo-overlay-standard/blob/5a471980b05a351bf57b7b60e6ebf0b2a8aa46c8/STANDARD.md). Only official stable `X.Y.Z` releases are tracked and up to two accepted versions are retained. Individual crates.io distfiles are verified against the unchanged upstream `Cargo.lock`. Discover → Prepare → Publish opens a Draft PR; the owner accepts and merges it. See [runs and recovery](docs/AUTOMATION.en.md) and [validation](docs/CI_AND_SECURITY.en.md).

[Stage 2 results](CHECKPOINT.md).
