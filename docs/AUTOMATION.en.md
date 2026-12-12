# Automation

[Русский](AUTOMATION.md)

## Update path

**Discover.** [Release watcher](../.github/workflows/release-watcher.yml) is scheduled daily at 06:17 UTC and can also be run manually on `main`. [`watch_release.py`](../scripts/watch_release.py) selects the newest official release with a numeric `X.Y.Z` tag (no `v`, drafts or prereleases), resolves its exact commit and annotated tag object if present, and checks for open PRs with the same automation head or exact release title. Closed PRs do not block retries. [Release update](../.github/workflows/release-update.yml) can also be run manually on `main` with an exact stable `release_tag` newer than the packaged version.

**Prepare.** [`prepare_release.py`](../scripts/prepare_release.py) uses an isolated checkout of the exact base SHA. It verifies source identity, packaging inputs, distfiles, the final Manifest and overlay policy, then runs pkgcheck and the [pinned Gentoo resolver](../scripts/ci/resolve.sh) for the candidate and fallback under both supported USE configurations. The handoff includes the patch, tree, base, run and attempt, upstream identity, distfile inventory and digests, and successful validation results.

**Publish.** [`publish_release.py`](../scripts/publish_release.py) runs after successful Prepare in a trusted `main` workflow. It verifies the artifact and candidate, rechecks upstream and remote state, and creates or reuses only a verified `automation/oo7-X.Y.Z` branch and Draft PR to `main`. It does not merge. Select `dry_run` for either manual workflow to preview without remote writes. Prepare dry-run checks release metadata and previews rotation; it skips downloads, package validation, handoff and Publish.

## Distfiles

Prepare compares the official tag archive with the archive for the resolved commit. Pinned `pycargoebuild` fetches individual crates.io distfiles and generates crate and license declarations in a scratch ebuild. Prepare verifies that `CRATES` matches the unchanged upstream `Cargo.lock` exactly and checks every registry crate's SHA-256 against it. Native `pkgdev manifest` regenerates the thin Manifest; retained fallback entries must be unchanged. When an update is accepted, the current ebuild becomes the fallback and any older fallback is removed. There is no aggregate crates archive or release asset publication.

## Retry and recovery

Inspect the job log and summary. A moved tag, distfile mismatch, Git dependency, changed build requirements or unresolved licensing stops automatic publication. Resolve the cause manually and apply the same validation and acceptance checks; do not edit `Cargo.lock` or replace trusted hashes to bypass a failure.

If `main` advanced, start a new run from current `main`. If a push succeeded but PR creation failed, inspect the branch SHA and open PRs before retrying Publish. A retry in the same run may reuse its successful Prepare artifact while available; if it is missing or expired, start a new run. Reuse an existing branch only if its tree and single parent match; conflicting or unknown branches and PRs require owner review. Do not overwrite or delete remote data to bypass a conflict. [Acceptance and runtime checks](CI_AND_SECURITY.en.md) are separate.
