# CI and validation

[Русский](CI_AND_SECURITY.md)

## CI and trust boundary

[CI](../.github/workflows/ci.yml) on PRs and pushes to `main` checks overlay policy, runs Python unittest and syncs the `gentoo` master for `pkgcheck scan --profile default/linux/amd64/23.0 --exit`. CI, Discover and Prepare are read-only; checkout does not persist credentials. Only Publish in trusted `main` context can push the automation branch and create a Draft PR. Dependabot proposes updates to pinned Actions. GitHub requires approval to run CI on a PR created with `GITHUB_TOKEN`: the owner selects **Approve workflows to run** on the PR. Missing CI is not a pass.

## Acceptance

The owner checks the exact PR commit, current `main`, diff and passing CI. Prepare's isolated `emerge --pretend` checks the candidate and fallback under `-pam -portal -systemd -test -debug` and `pam portal systemd test -debug`. Resolution does not prove compilation. Before merging, stage the Manifest distfiles in a separate Gentoo environment, disable networking, then run `ebuild app-crypt/oo7/oo7-X.Y.Z.ebuild install` with `USE="pam portal systemd test -debug"` and `FEATURES=test`. Confirm offline compilation and execution of upstream tests; inspect install paths, symlinks, coexistence of installed files and unchanged `Cargo.lock`. The command builds a staging image without merging. Record results for the exact candidate revision. On a failure, inspect the relevant step log; a successful rerun does not replace checking a changed candidate.

## Integration checks

Run integration checks separately with dummy data: startup outside GNOME and explicit activation ([#603](https://github.com/linux-credentials/oo7/issues/603)), locked-collection lookup via libsecret ([#614](https://github.com/linux-credentials/oo7/issues/614)), and PAM/daemon ordering during TTY login when the socket appears late ([#721](https://github.com/linux-credentials/oo7/issues/721)). Do not use the active session's D-Bus, PAM, or secrets. Check portal backend selection and that installation alone does not switch providers separately.
