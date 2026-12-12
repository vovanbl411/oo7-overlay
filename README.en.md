# oo7-overlay

[Русский](README.md)

Gentoo overlay for `app-crypt/oo7` 0.7.3 (`~amd64`). It always installs `oo7-daemon`, `oo7-daemon-login`, and `oo7-cli`. It uses upstream's native Rust crypto backend; upstream KWallet import support does not initiate a migration. Git/Cargo credential helpers and OpenRC integration are not packaged.

## Setup and installation

For acceptance testing in a separate Gentoo environment only: register the local checkout in `repos.conf` with `[oo7-overlay]`, `location = /path/to/oo7-overlay`, and `masters = gentoo`. Accept `~amd64` for `=app-crypt/oo7-0.7.3::oo7-overlay`. `emerge --pretend --verbose =app-crypt/oo7-0.7.3::oo7-overlay` shows the plan without installing. In the test environment, `emerge --ask =app-crypt/oo7-0.7.3::oo7-overlay` installs the package after confirmation.

| USE | Effect |
| --- | --- |
| `pam` (default) | Installs `pam_oo7.so` in Gentoo's PAM module directory; the helper is in `/usr/libexec`. Does not change PAM configuration. |
| `systemd` | Installs the daemon user unit and upstream systemd D-Bus alias. Does not enable the unit. |
| `portal` (off by default) | Adds `oo7-portal`, its descriptor, and a separate backend D-Bus service. Requires `systemd`. Enable only for testing: the desktop may select the backend after installation according to XDG Desktop Portal rules. |
| `test`, `debug` | Enable Portage tests and debug builds, respectively. |

## Installation is not activation

The package does not switch ownership of `org.freedesktop.secrets`, add a D-Bus activation file for it, or edit PAM, `portals.conf`, or session settings. GNOME Keyring stays installed. Do not start oo7 as Secret Service alongside the active provider; switching and rollback will be tested separately in a test session with dummy data. A successful build does not establish login, unlock, or portal compatibility.

## Maintenance

Releases are updated manually under [Gentoo Overlay Standard v0.5](https://github.com/vovanbl411/gentoo-overlay-standard/blob/5a471980b05a351bf57b7b60e6ebf0b2a8aa46c8/STANDARD.md). Initially the overlay retains one release. For an update, choose an official stable tag, record the commit SHA, verify the archive, and extract exact crate versions from the original `Cargo.lock` using `pycargoebuild` or by reading the lockfile directly. Do not change the lockfile. Verify the crates' SHA-256 hashes against the lockfile, refresh the Manifest using `pkgdev manifest`, and run the [checks](docs/CI_AND_SECURITY.en.md). If a source or checksum differs, stop and use the previously verified ebuild and Manifest; do not overwrite hashes to bypass the failure.

[Stage 2 results](CHECKPOINT.md).
