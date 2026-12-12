# CI and validation

[Русский](CI_AND_SECURITY.md)

[CI](../.github/workflows/ci.yml) on PRs and pushes to `main` syncs the `gentoo` master and runs `pkgcheck scan --profile default/linux/amd64/23.0 --exit`. CI has no write access and checkout does not persist credentials. Dependabot proposes updates to pinned Actions. The manual release process does not use a watcher, updater, or publish workflow.

Before acceptance, the owner reviews the diff, CI, and local checks for the exact candidate. In a separate Gentoo environment, check `emerge --pretend`, stage the Manifest distfiles, disable networking, and run `ebuild app-crypt/oo7/oo7-0.7.3.ebuild install` with `USE="pam portal systemd test"` and `FEATURES=test`. This builds the staging image without merging. Check paths, symlinks, coexistence of installed files, and that `Cargo.lock` is unchanged. For a CI failure, inspect the `Run pkgcheck` log; a successful rerun does not replace checking a changed candidate.

Run integration checks separately with dummy data: startup outside GNOME and explicit activation ([#603](https://github.com/linux-credentials/oo7/issues/603)), locked-collection lookup via libsecret ([#614](https://github.com/linux-credentials/oo7/issues/614)), and PAM/daemon ordering during TTY login when the socket appears late ([#721](https://github.com/linux-credentials/oo7/issues/721)). Do not use the active session's D-Bus, PAM, or secrets. Check portal backend selection and that installation alone does not switch providers separately.
