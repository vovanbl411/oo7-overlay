# Repository instructions

- Follow [Gentoo Overlay Standard v0.5](https://github.com/vovanbl411/gentoo-overlay-standard/blob/5a471980b05a351bf57b7b60e6ebf0b2a8aa46c8/STANDARD.md). The ebuild, upstream release and lockfile, README, and recorded validation are the sources of truth.
- Prepare releases manually. Verify the source and exact Cargo.lock crate set, generate the thin Manifest with pkgdev, and run pkgcheck, isolated Portage resolution, offline build/tests, and image inspection before acceptance. Do not commit generated caches.
- Keep oo7 installation separate from runtime activation. Do not modify the active system, sessions, PAM, portal selection, or the existing Secret Service. Use only disposable test state.
- Do not commit, push, publish, or change repository settings without owner authorization.
