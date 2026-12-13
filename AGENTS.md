# Repository instructions

- This repository is authoritative for oo7 packaging. Follow [Gentoo Overlay Standard v0.6](https://github.com/vovanbl411/gentoo-overlay-standard/blob/6873ecfe3765c95a1d258d8f0f32f8048b2b50b2/STANDARD.md). The ebuild, upstream release and lockfile define packaging; README and docs describe maintenance; CHECKPOINT.md records validation.
- Retain the current and previous stable ebuild, including fallback Manifest records. Preserve the untouched upstream Cargo.lock, individual verified crates.io distfiles and accepted USE and installation behavior. Changed build requirements, Git dependencies or unresolved licensing require owner review.
- Discover and Prepare are read-only; Publish accepts only verified candidates from main and opens a Draft PR. The owner reviews the exact head, diff and CI, then verifies offline compilation, upstream tests and the staging image before merging manually. Run checks applicable to the change; do not commit generated caches.
- Keep installation separate from runtime activation. Use disposable environments and data; do not modify the active system, sessions, PAM, portal selection, Secret Service or secrets, or migrate real data.
- Do not commit, push, publish or change repository settings without owner authorization.
