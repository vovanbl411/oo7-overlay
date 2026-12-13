# CI and security

[Русский](CI_AND_SECURITY.md)

## CI

F07 (Stage 07): keep the repeated unit tests in Prepare until the required CI check is verified to run and block merging on failure or a missing result for automation PRs.

[CI](../.github/workflows/ci.yml) runs on PRs into `main` and pushes to `main`. Require the **Gentoo metadata checks** job: it checks overlay policy, runs Python unit tests, syncs the Gentoo master and runs pkgcheck. **Prepare** additionally validates the final candidate and runs isolated `emerge --pretend` for both candidate and fallback with `-pam -portal -systemd -test -debug` and `pam portal systemd test -debug`. CI and resolver success do not establish build or runtime success.

## Permissions and acceptance

CI has `contents: read`. **Discover** and **Prepare** have `contents: read` and `pull-requests: read`. **Publish** uses `actions: read`, `contents: write` and `pull-requests: write` only in the trusted `main` context after successful Prepare. Checkout does not persist credentials. Publish verifies the base, artifact ID and digest, run and attempt, allowed diff and conflicting remote branches and PRs before writing.

The owner must configure protection for `main` against deletion, direct pushes and force-pushes, require **Gentoo metadata checks**, and merge manually without auto-merge. Verify that Actions permissions allow the workflow to create Draft PRs and that CI runs on them. If a PR created with `GITHUB_TOKEN` requires workflow approval, approve it and verify CI on the exact PR head. Missing results are not a pass. These are configuration requirements, not verified repository settings.

Before merging, review the exact head and diff against current `main`. In an isolated Gentoo environment, stage the verified Manifest distfiles, disable networking, and run `ebuild app-crypt/oo7/oo7-X.Y.Z.ebuild install` for the candidate version with `USE="pam portal systemd test -debug"` and `FEATURES=test`. Confirm offline compilation and the upstream tests, check that `Cargo.lock` is unchanged, and inspect the staging image for paths, symlink targets and file conflicts. This stages files without merging the package. Record the results for the exact revision.

## Runtime validation and recovery

Runtime validation is separate. Use only a disposable session and dummy data. Cases still to verify include startup outside GNOME and explicit activation ([#603](https://github.com/linux-credentials/oo7/issues/603)), lookup in a locked collection via libsecret ([#614](https://github.com/linux-credentials/oo7/issues/614)), and PAM/daemon ordering during TTY login when the socket appears late ([#721](https://github.com/linux-credentials/oo7/issues/721)). Check provider switching, portal selection and runtime rollback separately. Do not use the active session's PAM, D-Bus or secrets; do not migrate real data. Package rollback does not restore configuration or secrets.

For automation failures, see [Retry and recovery](AUTOMATION.en.md). Do not publish credentials or secret-bearing logs.
