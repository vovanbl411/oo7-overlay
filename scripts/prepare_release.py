#!/usr/bin/env python3
"""Prepare and validate one stable oo7 release in a disposable checkout."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import zlib
from pathlib import Path

from overlay_policy import OverlayPolicyError, overlay_state, parse_version, update_readme_versions, validate_overlay, version_text
from release_handoff import (
    CRATE, CRATES, DIGEST, LICENSE, MANIFEST, VALIDATIONS, archive_integrity, canonical_version,
    crate_files, declaration, distfile, ebuild, git, license_terms, manifest_entries, require,
    template_logic, verify_candidate_index, verify_checkout, verify_manifest,
)
from watch_release import UPSTREAM, gh_api, resolve_tag

SOURCE_URI = ('SRC_URI="https://github.com/linux-credentials/oo7/archive/refs/tags/${PV}.tar.gz '
              '-> ${P}.tar.gz\n\t${CARGO_CRATE_URIS}"')
REGISTRY = "registry+https://github.com/rust-lang/crates.io-index"


def upstream_tag(tag: str, commit: str = "", tag_object: str = "") -> dict:
    canonical_version(tag)
    identity = resolve_tag(tag)
    if commit:
        require(identity["target_commit_sha"] == commit and (identity["tag_object_sha"] or "") == tag_object,
                "Upstream tag changed after discovery.")
    verification = identity.pop("verification")
    if identity["tag_object_sha"]:
        require(isinstance(verification, dict) and type(verification.get("verified")) is bool
                and isinstance(verification.get("reason"), str) and bool(verification["reason"]),
                "Invalid GitHub signature verification metadata.")
        verified, reason = verification["verified"], verification["reason"]
        require((verified and reason == "valid") or (not verified and reason not in {"valid", "not-applicable"}),
                "Inconsistent tag verification result.")
        if verified:
            payload = verification.get("payload")
            require(isinstance(payload, str) and payload.splitlines()[:3] == [
                f"object {identity['target_commit_sha']}", "type commit", f"tag {tag}"],
                "GitHub verified payload does not identify this tag and commit.")
    else:
        verified, reason = False, "not-applicable"
    return {"tag": tag, **identity, "signature_verified": verified, "verification_reason": reason}


def verify_git_archive(path: Path, commit: str) -> None:
    """Read the whole gzip and tar before accepting Git's early commit-ID result."""
    try:
        with tempfile.TemporaryFile() as tar, gzip.open(path, "rb") as compressed:
            for block in iter(lambda: compressed.read(1024 * 1024), b""):
                require(tar.tell() + len(block) <= 256 * 1024 * 1024, "Upstream source tar is too large.")
                tar.write(block)
            tar.seek(0)
            with tarfile.open(fileobj=tar, mode="r:") as archive:
                initial_comment = archive.pax_headers.get("comment")
                for _member in archive:
                    pass
                final_comment = archive.pax_headers.get("comment")
                tar.seek(archive.offset)
                # tarfile can stop at an invalid header or EOF. Require the tar
                # terminator and zero-only padding beyond the last parsed member.
                if tar.read(1024) != bytes(1024) or any(
                    any(block) for block in iter(lambda: tar.read(65536), b"")
                ):
                    raise OverlayPolicyError("Source tar is incomplete or has invalid trailing data.")
            tar.seek(0)
            # Git intentionally reads only a prefix. A seekable file avoids SIGPIPE.
            result = subprocess.run(
                ["git", "get-tar-commit-id"], stdin=tar, capture_output=True, check=False
            )
    except (EOFError, OSError, tarfile.TarError, zlib.error) as error:
        raise OverlayPolicyError("Source gzip/tar integrity check failed.") from error
    if (
        result.returncode or result.stdout != (commit + "\n").encode("ascii")
        or initial_comment != commit or final_comment != commit
    ):
        raise OverlayPolicyError("Source tar commit ID is missing, malformed or different from discovery.")


def source_url(tag: str) -> str:
    return f"https://github.com/{UPSTREAM}/archive/refs/tags/{tag}.tar.gz"


def inspect_upstream(tag: str, commit: str = "", tag_object: str = "") -> dict:
    canonical_version(tag)
    release = gh_api(f"repos/{UPSTREAM}/releases/tags/{tag}")
    require(isinstance(release, dict) and release.get("tag_name") == tag
            and release.get("draft") is False and release.get("prerelease") is False,
            "Not an official stable upstream release.")
    return {**upstream_tag(tag, commit, tag_object), "url": source_url(tag)}


def fetch_archive(url: str, path: Path, redirect: str, env: dict) -> None:
    result = subprocess.run(["curl", "--disable", "--fail", "--silent", "--show-error", "--location",
                             "--max-redirs", "3", "--proto", "=https", "--proto-redir", "=https",
                             "--max-time", "180", "--max-filesize", "67108864",
                             "--output", str(path), "--write-out", "%{url_effective}", url],
                            check=True, stdout=subprocess.PIPE, text=True, env=env)
    require(result.stdout in {url, redirect}, "Unexpected GitHub archive URL.")


def digest(path: Path, algorithm: str = "sha256") -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, algorithm).hexdigest()


def source_tree(path: Path, prefix: str, commit: str, extract: Path | None = None) -> dict:
    """Compare archive trees without assuming the two gzip streams are identical."""
    verify_git_archive(path, commit)
    inventory = {}
    with tarfile.open(path, "r:gz") as tar:
        members = tar.getmembers()
        by_name = {}
        for member in members:
            parts = member.name.split("/")
            require(parts[0] == prefix and not set(parts) & {"", ".", ".."} and "\\" not in member.name
                    and (member.isdir() or len(parts) > 1 and (member.issym() or member.type in
                         {tarfile.REGTYPE, tarfile.AREGTYPE})),
                    f"Unsupported archive path or type: {member.name!r}.")
            require(member.name not in by_name, f"Duplicate archive path: {member.name!r}.")
            by_name[member.name] = member
        for member in members:
            parent = posixpath.dirname(member.name)
            require(not parent or parent in by_name and by_name[parent].isdir(),
                    f"Archive path has no regular directory parent: {member.name!r}.")
            name = member.name[len(prefix) + 1:]
            if member.issym():
                target = posixpath.normpath(posixpath.join(parent, member.linkname))
                require(not member.linkname.startswith("/") and "\\" not in member.linkname
                        and target.startswith(prefix + "/") and target in by_name and by_name[target].isfile(),
                        f"Archive symlink does not point to an internal regular file: {member.name!r}.")
                inventory[name] = ("symlink", member.linkname)
            elif member.isfile():
                with tar.extractfile(member) as stream:
                    inventory[name] = (member.mode, hashlib.file_digest(stream, "sha256").hexdigest())
            else:
                inventory[name] = None
        require(all(f"{prefix}/{name}" in by_name and by_name[f"{prefix}/{name}"].isfile()
                    for name in ("Cargo.toml", "Cargo.lock", "LICENSE")),
                "Archive is missing a regular Cargo.toml, Cargo.lock or LICENSE.")
        if extract is not None:
            tar.extractall(extract, filter="data")
    return inventory


def download_source(tag: str, commit: str, archive: Path, work: Path, env: dict) -> Path:
    codeload = f"https://codeload.github.com/{UPSTREAM}/tar.gz"
    fetch_archive(source_url(tag), archive, f"{codeload}/refs/tags/{tag}", env)
    pinned = work / f"commit-{tag}.tar.gz"
    fetch_archive(f"https://github.com/{UPSTREAM}/archive/{commit}.tar.gz", pinned, f"{codeload}/{commit}", env)
    require(source_tree(pinned, f"oo7-{commit}", commit) == source_tree(archive, f"oo7-{tag}", commit, work),
            f"Source archive for {tag} differs from commit {commit}.")
    return work / f"oo7-{tag}"


def lock_crates(source: Path) -> dict[str, str]:
    packages = tomllib.loads((source / "Cargo.lock").read_text()).get("package")
    require(isinstance(packages, list), "Invalid Cargo.lock package list.")
    crates = {}
    for package in packages:
        require(isinstance(package, dict), "Invalid Cargo.lock package entry.")
        if "source" not in package:
            require("checksum" not in package, "Local Cargo.lock package has a registry checksum.")
            continue
        origin, name, version = package["source"], package.get("name"), package.get("version")
        if isinstance(origin, str) and origin.startswith("git+"):
            raise OverlayPolicyError(f"Unsupported Git dependency in Cargo.lock: {name}; owner review required.")
        require(origin == REGISTRY, f"Unsupported Cargo.lock source for {name}: {origin!r}.")
        checksum = package.get("checksum")
        require(isinstance(name, str) and isinstance(version, str) and CRATE.fullmatch(f"{name}@{version}")
                and isinstance(checksum, str) and DIGEST.fullmatch(checksum),
                f"Invalid registry crate or checksum: {name}@{version}.")
        filename = f"{name}-{version}.crate"
        require(filename not in crates, f"Duplicate registry crate distfile: {filename}.")
        crates[filename] = checksum
    require(bool(crates), "Cargo.lock contains no crates.io dependencies.")
    return crates


def verify_crates(distdir: Path, expected: dict, text: str) -> None:
    require(set(crate_files(text)) == set(expected), "CRATES does not exactly match Cargo.lock.")
    actual = {file.name for file in distdir.iterdir()}
    require(actual == set(expected), f"Crate distfiles differ: missing {sorted(set(expected) - actual)}, "
            f"unexpected {sorted(actual - set(expected))}.")
    for name, checksum in sorted(expected.items()):
        file = distdir / name
        require(not file.is_symlink() and file.is_file() and digest(file) == checksum,
                f"Crate checksum mismatch: {name}.")


def check_source_contract(previous: Path, source: Path, previous_tag: str, tag: str) -> None:
    """Any unfamiliar build metadata is a manual review, not a best-effort bump."""
    def inputs(root: Path, version: str) -> dict:
        result = {}
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            name = path.relative_to(root).as_posix()
            if path.name == "Cargo.toml":
                cargo = tomllib.loads(path.read_text())
                for package in (cargo.get("package", {}), cargo.get("workspace", {}).get("package", {})):
                    if package.get("version") == version:
                        package["version"] = "<release>"
                # Local dependency version constraints follow the same workspace bump.
                for table in (cargo, cargo.get("workspace", {}), *cargo.get("target", {}).values()):
                    for kind in ("dependencies", "build-dependencies", "dev-dependencies"):
                        for dep in table.get(kind, {}).values():
                            if isinstance(dep, dict) and "path" in dep and dep.get("version") == version:
                                dep["version"] = "<release>"
                if name == "Cargo.toml":
                    require(cargo.get("workspace", {}).get("package", {}).get("version") == "<release>",
                            f"Cargo workspace version does not match release {version}.")
                result[name] = cargo
            elif (path.name in {"meson.build", "meson.options", "meson_options.txt", "build.rs",
                                "rust-toolchain", "rust-toolchain.toml"}
                  or path.suffix == ".wrap" or path.name.startswith(("LICENSE", "COPYING"))
                  or ".cargo" in path.relative_to(root).parts):
                result[name] = digest(path)
        return result

    before, after = inputs(previous, previous_tag), inputs(source, tag)
    changed = sorted(name for name in before.keys() | after.keys() if before.get(name) != after.get(name))
    require(not changed, f"Upstream build or license inputs changed; owner review required: {', '.join(changed)}.")


def check_changed_crates(distdir: Path, previous: set[str], candidate: set[str]) -> None:
    # Check native linkage and licensing that pycargoebuild can only warn about.
    for name in sorted(previous ^ candidate):
        with tarfile.open(distdir / name, "r:gz") as crate:
            with crate.extractfile(f"{name.removesuffix('.crate')}/Cargo.toml") as manifest:
                package = tomllib.loads(manifest.read().decode())["package"]
        require(not package.get("links"), f"Native Cargo dependency changed: {name}; owner review required.")
        if name in candidate:
            require(isinstance(package.get("license"), str) and bool(package["license"].strip())
                    and not package.get("license-file"), f"Unresolved crate license: {name}; owner review required.")


def generate_crates(root: Path, source: Path, distdir: Path, template: str, env: dict) -> tuple[str, str]:
    """Take only crate and license metadata from pycargoebuild's scratch ebuild."""
    scratch = distdir.parent / "generated.ebuild"
    scratch.write_text(template + '\n# Dependent crate licenses\nLICENSE+=""\n')
    # The root is a virtual workspace; use cli/Cargo.toml to locate its lockfile.
    subprocess.run(["pycargoebuild", "--no-config", "--fill-crates", "--no-manifest", "--distdir", str(distdir),
                    "--license-mapping", str(root / "license-mapping.conf"), "--inplace", str(scratch), "cli"],
                   cwd=source, env=env, check=True)
    generated = scratch.read_text()
    terms = declaration(re.compile(r'^LICENSE\+="([^\"]*)"', re.MULTILINE), generated)[1]
    require(bool(terms.split()), "No generated crate license metadata; owner review required.")
    updated = CRATES.sub(lambda _: declaration(CRATES, generated)[0], template)
    return updated, " ".join(terms.split())


def update_license(text: str, previous: str, generated: str) -> str:
    # The fallback already has a reviewed license selection. For a changed
    # expression, only accept terms already present in that selection; requiring
    # all of those terms also satisfies any generated alternatives.
    if previous == generated:
        return text
    terms = set(generated.split()) - {"||", "(", ")"}
    accepted = license_terms(text)
    require(terms <= accepted, f"New or unresolved crate license terms; owner review required: {sorted(terms - accepted)}.")
    others = sorted(terms - {"MIT"})
    value = 'LICENSE="MIT' + ('\n\t' + ' '.join(others) if others else '') + '"'
    return LICENSE.sub(lambda _: value, text)


def rotate(root: Path, version: str, text: str) -> None:
    state = validate_overlay(root)
    require(parse_version(version) > state.current.version, "Release is not newer than the packaged version.")
    (root / ebuild(version)).write_text(text)
    if state.fallback:
        state.fallback.path.unlink()
    state = overlay_state(root)
    for name in ("README.md", "README.en.md"):
        update_readme_versions(root / name, state)
    validate_overlay(root)


def prepare(root: Path, tag: str, commit: str, tag_object: str, dry_run: bool, env: dict) -> None:
    root = root.resolve()
    base = env["GITHUB_SHA"]
    verify_checkout(root, base)
    version = canonical_version(tag)
    state = validate_overlay(root)
    current = version_text(state.current.version)
    removed = version_text(state.fallback.version) if state.fallback else None
    require(parse_version(version) > state.current.version, "Release is not newer than the packaged version.")
    require(not tag_object or bool(commit), "Tag object requires an expected commit.")
    if "/release-watcher.yml@" in env.get("GITHUB_WORKFLOW_REF", ""):
        require(bool(commit), "Watcher must provide the expected commit.")
    source = inspect_upstream(tag, commit, tag_object)
    print(f"Candidate {tag} at {source['target_commit_sha']}; retain {current}", flush=True)
    summary_path = Path(env["GITHUB_STEP_SUMMARY"])
    if dry_run:
        with summary_path.open("a") as summary:
            print(f"Dry-run: remove {removed or 'nothing'}, retain {current}, add {version}.", file=summary)
            print("Source archive, validation, artifact and Publish: not run.", file=summary)
        return

    temp = Path(env["RUNNER_TEMP"])
    # Package tooling must not inherit GH_TOKEN or runner credentials.
    tools = {key: env[key] for key in ("PATH", "LANG", "LC_ALL", "USER", "PYTHONDONTWRITEBYTECODE") if key in env}
    workspace = temp / "oo7-overlay"
    subprocess.run(["git", "clone", "--no-local", "--no-checkout", str(root), str(workspace)], env=tools, check=True)
    git(workspace, "remote", "remove", "origin")
    git(workspace, "checkout", "--detach", base)
    verify_checkout(workspace, base)
    work = temp / "oo7-prepare"
    work.mkdir()
    tools["HOME"] = str(work)
    distdir, previous_crates, new_crates = (work / name for name in ("dist", "fallback", "candidate"))
    for path in (distdir, previous_crates, new_crates):
        path.mkdir()
    previous = inspect_upstream(current)
    old_archive, archive = (distdir / distfile(v) for v in (current, version))
    old_source = download_source(current, previous["target_commit_sha"], old_archive, work, tools)
    candidate_source = download_source(tag, source["target_commit_sha"], archive, work, tools)
    lock_path = candidate_source / "Cargo.lock"
    lock_hash = digest(lock_path)
    lock = lock_crates(candidate_source)
    old_lock = lock_crates(old_source)
    template = state.current.path.read_text()
    require(SOURCE_URI in template and set(crate_files(template)) == set(old_lock),
            "Fallback ebuild source URI or CRATES does not match the accepted source.")
    base_manifest = (root / MANIFEST).read_bytes()
    accepted = manifest_entries(base_manifest)
    old_info = archive_integrity(old_archive)
    require(accepted.get(old_archive.name, "").split() == ["DIST", old_archive.name, str(old_info["size"]),
            "BLAKE2B", old_info["blake2b"], "SHA512", old_info["sha512"]], "Fallback archive differs from accepted Manifest.")
    check_source_contract(old_source, candidate_source, current, tag)
    print("Source identity and upstream build inputs: passed", flush=True)
    # Both generators use native pycargoebuild downloads; seed the candidate cache with shared crates.
    with (work / "license-mapping.conf").open("wb") as mapping:
        subprocess.run(["bash", str(root / "scripts/ci/resolve.sh"), "license-map"], env=tools, check=True, stdout=mapping)
    old_generated, old_licenses = generate_crates(work, old_source, previous_crates, template, tools)
    verify_crates(previous_crates, old_lock, old_generated)
    verify_crates(previous_crates, old_lock, template)
    for name in old_lock.keys() & lock.keys():
        require(old_lock[name] == lock[name], f"Candidate changed published crate checksum: {name}.")
        shutil.copyfile(previous_crates / name, new_crates / name)
    text, licenses = generate_crates(work, candidate_source, new_crates, template, tools)
    text = update_license(text, old_licenses, licenses)
    verify_crates(new_crates, lock, text)
    require(template_logic(text) == template_logic(template), "Candidate changed package-specific ebuild logic.")
    for name in old_lock.keys() | lock.keys():
        shutil.copyfile((new_crates if name in lock else previous_crates) / name, distdir / name)
    check_changed_crates(distdir, set(old_lock), set(lock))
    rotate(workspace, version, text)
    print("Exact CRATES, crate checksums and rotation: passed", flush=True)
    inventory = {archive.name: None, **lock}
    integrity = {name: {**archive_integrity(distdir / name), "sha256": digest(distdir / name)} for name in sorted(inventory)}
    # Freeze all expected changes except Manifest before native tools run.
    git(workspace, "add", "-A")
    before = git(workspace, "write-tree").decode().strip()
    for command in (["pmaint", "sync", "--import-masters", "."],
                    ["pkgdev", "manifest", "--distdir", str(distdir), "app-crypt/oo7"],
                    ["pkgcheck", "scan", "--profile", "default/linux/amd64/23.0", "--exit"],
                    ["bash", str(root / "scripts/ci/resolve.sh"), "resolve", str(workspace), version, current]):
        subprocess.run(command, cwd=workspace, env=tools, check=True)
    require(digest(lock_path) == lock_hash, "Cargo.lock changed during preparation.")
    require(all(archive_integrity(distdir / name) == {k: info[k] for k in ("size", "blake2b", "sha512")}
                for name, info in integrity.items()), "Candidate distfile changed during validation.")
    fallback = {old_archive.name, *old_lock}
    for name in sorted(fallback):
        info = archive_integrity(distdir / name)
        require(accepted.get(name, "").split() == ["DIST", name, str(info["size"]), "BLAKE2B",
                info["blake2b"], "SHA512", info["sha512"]], f"Fallback distfile differs from accepted Manifest: {name}.")
    verify_manifest((workspace / MANIFEST).read_bytes(), base_manifest, inventory, fallback, integrity)
    git(workspace, "add", "-A")
    require(not git(workspace, "diff", "--cached", "--name-status", before, "--", ".", f":(exclude){MANIFEST}"),
            "Validation modified files outside the Manifest.")
    tree = verify_candidate_index(workspace, version, removed)
    validate_overlay(workspace)
    evidence = {"base": base, "tree": tree, "run": env["GITHUB_RUN_ID"], "attempt": env["GITHUB_RUN_ATTEMPT"],
                "tag": tag, "source": source, "lock_sha256": lock_hash, "crates": lock, "distfiles": integrity,
                "validation": dict.fromkeys(VALIDATIONS, "passed")}
    handoff = temp / "release-handoff"
    handoff.mkdir()
    (handoff / "release.json").write_text(json.dumps(evidence, indent=2) + "\n")
    (handoff / "candidate.patch").write_bytes(git(workspace, "diff", "--cached", "--binary", "--full-index",
                                                   "--no-renames", "--no-ext-diff", "--no-textconv"))
    with summary_path.open("a") as summary:
        print(f"Candidate `{tag}` at `{source['target_commit_sha']}` on `{base}` (tree `{tree}`).", file=summary)
        print(f"Cargo.lock SHA-256 `{lock_hash}`; {len(lock)} registry crates.", file=summary)
        print(f"Passed: {', '.join(VALIDATIONS)}. Offline build, tests and image inspection: not run.", file=summary)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository-root", type=Path, default=Path.cwd())
    parser.add_argument("--release-tag", required=True)
    parser.add_argument("--commit", default="")
    parser.add_argument("--tag-object", default="")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        prepare(args.repository_root, args.release_tag, args.commit, args.tag_object, args.dry_run, dict(os.environ))
        return 0
    except (OverlayPolicyError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError, tarfile.TarError) as error:
        print(f"Prepare failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
