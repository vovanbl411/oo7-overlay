# Stable release automation

[Русский](AUTOMATION.md)

## Release and source policy

Track official upstream releases with numeric `X.Y.Z` tags (no `v`), excluding drafts and prereleases. Keep the newest accepted version and its immediate predecessor for rollback; until the first update, only `0.7.3` is present. Use the official GitHub source archive and individual crates.io distfiles through `CRATES` and `${CARGO_CRATE_URIS}`. The overlay hosts no release assets.

## Discover → Prepare → Publish

1. [Release watcher](../.github/workflows/release-watcher.yml) runs daily or manually. `scripts/watch_release.py` selects the greatest numeric stable release, resolves its exact commit and annotated tag object (if present), and checks for open PRs with the same automation head or exact release title. Closed PRs do not block retries.
2. [Release update](../.github/workflows/release-update.yml) runs `scripts/prepare_release.py` with read-only permissions. Prepare verifies the tag, compares the tag and commit archive trees, and works from a clean checkout of the exact base SHA. Pinned `pycargoebuild` fetches crates and generates crate/license declarations in a scratch ebuild. Prepare verifies exact correspondence with the unmodified upstream `Cargo.lock` and every registry crate's SHA-256. It preserves the package logic, regenerates the thin Manifest with `pkgdev manifest`, checks that all retained distfile entries still match the accepted Manifest, and runs overlay policy, pkgcheck, and the isolated Portage resolver for both versions. The handoff contains the candidate patch and evidence bound to the base, source identity, distfile inventory/digests, Git tree, workflow run/attempt, and completed checks.
3. `scripts/publish_release.py` runs only from a trusted `main` workflow in the owner repository. It verifies the successful Prepare job, exact artifact, source identity, candidate tree, allowed changes, and remote state. It creates or reuses only a verified `automation/oo7-X.Y.Z` branch and opens or confirms a Draft PR to `main`. Nothing is automatically merged. See [CI and acceptance](CI_AND_SECURITY.en.md).

## Manual runs and dry-run

On the repository's **Actions** tab, choose **Release watcher → Run workflow** on `main` to discover the newest release or **Release update → Run workflow** on `main` and enter an exact stable `release_tag` newer than the packaged version. For either workflow, select `dry_run` to preview without remote writes. Discovery still checks upstream and open PRs; Prepare previews the version rotation and verifies release/tag metadata, but does not download sources, run package validation, produce an artifact, or run Publish. No preview is needed if the package is already current.

## Failures and recovery

Read the job log and summary. A moved tag, changed accepted digest, missing crate, Git dependency, changed Cargo/Meson/native build requirements or unresolved licensing stops Prepare. Review the concrete change and prepare a manual update when necessary; apply the same source, validation and acceptance checks. Do not edit `Cargo.lock` or replace trusted hashes to work around a failure.

If `main` advanced, start a new run on current `main`. If a push succeeded but the PR failed, inspect the reported branch SHA and open PRs before retrying Publish. A retry in the same run may use the successful earlier Prepare attempt while its artifact is available. If absent or expired, run again from current `main`. An existing branch is reused only when its tree and single parent match; a conflicting or unknown branch/PR requires owner review. Never force-push over a conflict or delete a branch without inspecting it. Until acceptance, `main` and the installed system are unchanged.
