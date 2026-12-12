#!/usr/bin/env python3
"""Shared checks for release candidates and their handoff."""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import subprocess
from pathlib import Path

from overlay_policy import OverlayPolicyError, parse_version, version_text

MANIFEST = Path("app-crypt/oo7/Manifest")
ARCHIVE_LIMIT = 1024 * 1024
GIT_OID = re.compile(r"[0-9a-f]{64}")
SHA = re.compile(r"[0-9a-f]{40}")
DIGEST = re.compile(r"[0-9a-f]{64}")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise OverlayPolicyError(message)


def git(root: Path, *args: str, env: dict | None = None, input: bytes | None = None) -> bytes:
    result = subprocess.run(["git", "-C", str(root), *args], env=env, input=input, capture_output=True)
    if result.returncode:
        message = f"Git {args[0]} failed (exit {result.returncode})"
        if env is None and args[0] not in {"fetch", "push", "ls-remote", "clone", "pull", "remote", "config"}:
            output = (result.stdout + b"\n" + result.stderr).decode("utf-8", errors="replace").strip()
            if output:
                message += f": {output}"
        else:
            message += ": authenticated or remote operation; output suppressed"
        raise OverlayPolicyError(message)
    return result.stdout


def verify_checkout(root: Path, sha: str) -> None:
    require(bool(GIT_OID.fullmatch(sha)), "Invalid base SHA.")
    require(git(root, "rev-parse", "HEAD").decode().strip() == sha, "Checkout differs from base.")
    require(not git(root, "status", "--porcelain", "--untracked-files=all"), "Checkout is not clean.")


def canonical_version(tag: str) -> str:
    require(isinstance(tag, str), "Invalid release tag.")
    return version_text(parse_version(tag))


def ebuild(version: str) -> Path:
    return MANIFEST.parent / f"oo7-{version}.ebuild"


def distfile(version: str) -> str:
    return f"oo7-{version}.tar.gz"


def archive_integrity(path: Path) -> dict:
    with path.open("rb") as stream:
        size = os.fstat(stream.fileno()).st_size
        hashes = {}
        for name in ("blake2b", "sha512"):
            stream.seek(0)
            hashes[name] = hashlib.file_digest(stream, name).hexdigest()
    return {"size": size, **hashes}


def manifest_entries(data: bytes) -> dict[str, str]:
    entries = {}
    for line in data.decode().splitlines():
        fields = line.split()
        require(len(fields) == 7 and fields[0] == "DIST" and fields[1] not in entries
                and re.fullmatch(r"[1-9][0-9]*", fields[2]) is not None
                and fields[3] == "BLAKE2B" and fields[5] == "SHA512"
                and all(re.fullmatch(r"[0-9a-f]{128}", fields[i]) for i in (4, 6)),
                "Invalid Manifest DIST entry.")
        entries[fields[1]] = line
    return entries


CRATES = re.compile(r'^CRATES="([^"]*)"', re.MULTILINE)
LICENSE = re.compile(r'^LICENSE="([^"]*)"', re.MULTILINE)
CRATE = re.compile(r"[A-Za-z0-9_-]+@[0-9]+\.[0-9]+\.[0-9]+(?:[-+][A-Za-z0-9.+-]+)?")
LICENSE_TERM = re.compile(r"[A-Za-z0-9][A-Za-z0-9+_.-]*")
VALIDATIONS = ("source", "cargo-lock", "crate-checksums", "manifest", "overlay-policy", "pkgcheck",
               "portage-minimal", "portage-full")


def declaration(pattern: re.Pattern, text: str) -> re.Match:
    matches = list(pattern.finditer(text))
    require(len(matches) == 1, f"Expected one {pattern.pattern.split('=')[0][1:]} declaration.")
    return matches[0]


def crate_files(text: str) -> dict[str, str]:
    crates = declaration(CRATES, text)[1].split()
    require(bool(crates) and all(CRATE.fullmatch(crate) for crate in crates), "Invalid CRATES declaration.")
    files = {f"{crate.replace('@', '-')}.crate": crate for crate in crates}
    require(len(files) == len(crates), "Duplicate crate distfile in CRATES.")
    return files


def template_logic(text: str) -> str:
    declaration(CRATES, text)
    declaration(LICENSE, text)
    return LICENSE.sub('LICENSE=""', CRATES.sub('CRATES=""', text))


def license_terms(text: str) -> set[str]:
    terms = set(declaration(LICENSE, text)[1].split())
    require("MIT" in terms and all(LICENSE_TERM.fullmatch(term) for term in terms),
            "Unsupported oo7 LICENSE metadata; review manually.")
    return terms


def verify_manifest(data: bytes, base: bytes, candidate: dict, fallback: set[str], integrity: dict) -> None:
    entries = manifest_entries(data)
    require(set(entries) == set(candidate) | fallback, "Unexpected Manifest entry set.")
    previous = manifest_entries(base)
    for name in sorted(fallback):
        require(entries[name] == previous.get(name), f"Retained DIST changed: {name}.")
    require(isinstance(integrity, dict) and set(integrity) == set(candidate), "Unexpected distfile inventory.")
    for name, info in integrity.items():
        require(isinstance(info, dict) and set(info) == {"size", "blake2b", "sha512", "sha256"}
                and type(info["size"]) is int and isinstance(info["sha256"], str)
                and DIGEST.fullmatch(info["sha256"]), f"Invalid integrity evidence: {name}.")
        expected = ["DIST", name, str(info["size"]), "BLAKE2B", info["blake2b"], "SHA512", info["sha512"]]
        require(entries[name].split() == expected, f"Manifest differs from verified distfile: {name}.")
        require(candidate[name] is None or candidate[name] == info["sha256"],
                f"Distfile does not match Cargo.lock evidence: {name}.")


def verify_candidate_index(root: Path, version: str, removed: str | None) -> str:
    expected = {(b"M", b"README.md"), (b"M", b"README.en.md"),
                (b"M", str(MANIFEST).encode()), (b"A", str(ebuild(version)).encode())}
    if removed is not None:
        expected.add((b"D", str(ebuild(removed)).encode()))
    entries = git(root, "diff", "--cached", "--no-renames", "--name-status", "-z").split(b"\0")
    actual = set(zip(entries[::2], entries[1::2]))
    if entries[-1] != b"" or len(entries) != 2 * len(expected) + 1 or actual != expected:
        missing = sorted(expected - actual)
        unexpected = sorted(actual - expected)
        raise OverlayPolicyError(f"Unexpected staged candidate changes: missing {missing!r}; unexpected {unexpected!r}.")
    git(root, "diff", "--cached", "--check")
    for status, name in expected:
        path = name.decode()
        if status == b"D":
            mode = git(root, "ls-tree", "HEAD", "--", path)
            require(mode.startswith(b"100644 blob "), f"Unexpected base file mode: {path} (D).")
        else:
            mode = git(root, "ls-files", "--stage", "--", path)
            require(mode.startswith(b"100644 "), f"Unexpected staged file mode: {path} ({status.decode()}).")
    return git(root, "write-tree").decode().strip()


def read_artifact(download: Path) -> tuple[dict, bytes]:
    require(stat.S_ISDIR(download.lstat().st_mode), "Artifact download is not a regular directory.")
    paths = {path.name: path for path in download.iterdir()}
    require(set(paths) == {"release.json", "candidate.patch"}, "Unexpected artifact paths.")
    for path in paths.values():
        require(stat.S_ISREG(path.lstat().st_mode) and path.stat().st_size <= ARCHIVE_LIMIT,
                "Invalid artifact file.")
    return json.loads(paths["release.json"].read_bytes()), paths["candidate.patch"].read_bytes()
