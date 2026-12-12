from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import prepare_release as prepare
from overlay_policy import OverlayPolicyError, overlay_state
from release_handoff import CRATES, MANIFEST, archive_integrity, ebuild, git, template_logic
from test_overlay_policy import create_overlay

COMMIT = "a" * 40
TAG_OBJECT = "b" * 40
PREVIOUS, CURRENT, TAG = "5.5.0", "5.6.0", "5.7.0"
SHARED, OLD, NEW = "shared-1.0.0.crate", "previous-1.0.0.crate", "candidate-1.0.0.crate"
SOURCE = "[workspace.package]\nversion = '%s'\nlicense = 'MIT'\n"


def source_evidence(tag=TAG):
    return {"tag": tag, "url": prepare.source_url(tag), "target_commit_sha": COMMIT,
            "tag_object_sha": TAG_OBJECT, "signature_verified": False, "verification_reason": "unsigned"}


def checksum(name):
    return hashlib.sha256(name.encode()).hexdigest()


def dist_line(name, path):
    info = archive_integrity(path)
    return f"DIST {name} {info['size']} BLAKE2B {info['blake2b']} SHA512 {info['sha512']}\n"


def crate_block(names):
    return 'CRATES="\n' + ''.join('\t' + name.removesuffix('.crate').replace('-1.0.0', '@1.0.0') + '\n'
                                 for name in sorted(names)) + '"'


def copy_overlay(root, versions=(PREVIOUS, CURRENT)):
    create_overlay(root, versions)
    template = overlay_state(Path(__file__).parents[1]).current.path.read_text()
    for version in versions:
        names = {SHARED, OLD} if version == CURRENT else {SHARED}
        (root / ebuild(version)).write_text(CRATES.sub(crate_block(names), template))
    with tempfile.TemporaryDirectory() as temp:
        entries = []
        names = {f"oo7-{version}.tar.gz" for version in versions} | {SHARED, OLD}
        for name in sorted(names):
            dist = Path(temp) / name
            dist.write_text(name)
            entries.append(dist_line(name, dist))
        (root / MANIFEST).write_text(''.join(entries))
    (root / '.gitignore').write_text('/metadata/md5-cache/\n')
    git(root, "init", "--object-format=sha256", "-q")
    git(root, "config", "--local", "commit.gpgsign", "false")
    git(root, "config", "--local", "core.hooksPath", "/dev/null")
    git(root, "add", "-A")
    git(root, "-c", "user.name=test", "-c", "user.email=test@example.invalid", "commit", "-qm", "fixture")
    return git(root, "rev-parse", "HEAD").decode().strip()


def write_lock(path, names):
    path.write_text('version = 4\n' + ''.join(
        f'[[package]]\nname = "{name.split("-")[0]}"\nversion = "1.0.0"\n'
        f'source = "{prepare.REGISTRY}"\nchecksum = "{checksum(name)}"\n' for name in sorted(names)))


def fixture_prepare(root, env):
    """Use the production guard, rotation, crate checks, Manifest checks and handoff.

    Stand in only for upstream retrieval, pycargoebuild, and native Gentoo tools.
    """
    def source(tag, commit, archive, work, tools):
        archive.write_text(archive.name)
        subtree = work / f"oo7-{tag}"
        subtree.mkdir()
        (subtree / "Cargo.toml").write_text(SOURCE % tag)
        (subtree / "LICENSE").write_text('MIT\n')
        write_lock(subtree / 'Cargo.lock', {SHARED, OLD if tag == CURRENT else NEW})
        return subtree

    def generate(work, source_dir, distdir, text, tools):
        names = prepare.lock_crates(source_dir)
        for name in names:
            (distdir / name).write_text(name)
        return CRATES.sub(crate_block(names), text), "MIT Apache-2.0"

    real_run = subprocess.run

    def native(command, *args, **kwargs):
        if command[0] == 'pkgdev':
            distdir = Path(command[3])
            (kwargs['cwd'] / MANIFEST).write_text(''.join(dist_line(path.name, path) for path in sorted(distdir.iterdir())))
        elif command[0] not in {'bash', 'pmaint', 'pkgcheck'}:
            return real_run(command, *args, **kwargs)
        return subprocess.CompletedProcess(command, 0)

    with ExitStack() as stack:
        stack.enter_context(patch.object(prepare, 'inspect_upstream', side_effect=lambda tag, *_: source_evidence(tag)))
        stack.enter_context(patch.object(prepare, 'download_source', side_effect=source))
        stack.enter_context(patch.object(prepare, 'generate_crates', side_effect=generate))
        stack.enter_context(patch.object(prepare, 'check_changed_crates'))
        stack.enter_context(patch.object(prepare.subprocess, 'run', side_effect=native))
        prepare.prepare(root, TAG, COMMIT, TAG_OBJECT, False, env)


class PrepareTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name)
        self.root = self.temp / 'repo'
        self.root.mkdir()
        self.env = {**os.environ, 'RUNNER_TEMP': str(self.temp), 'GITHUB_STEP_SUMMARY': str(self.temp / 'summary'),
                    'GITHUB_RUN_ID': '100', 'GITHUB_RUN_ATTEMPT': '1'}

    def test_prepare_first_rotation_retains_initial_package(self):
        self.env['GITHUB_SHA'] = copy_overlay(self.root, (CURRENT,))
        fixture_prepare(self.root, self.env)
        candidate = self.temp / 'oo7-overlay'
        self.assertEqual((self.root / ebuild(CURRENT)).read_bytes(), (candidate / ebuild(CURRENT)).read_bytes())
        self.assertEqual(template_logic((self.root / ebuild(CURRENT)).read_text()),
                         template_logic((candidate / ebuild(TAG)).read_text()))
        self.assertEqual(git(self.root, 'status', '--porcelain'), b'')

    def test_prepare_guard_and_dry_run(self):
        self.env['GITHUB_SHA'] = copy_overlay(self.root)
        with patch.object(prepare, 'inspect_upstream', return_value=source_evidence()) as api:
            with self.assertRaisesRegex(OverlayPolicyError, 'not newer'):
                prepare.prepare(self.root, CURRENT, '', '', True, self.env)
            api.assert_not_called()
            prepare.prepare(self.root, TAG, COMMIT, TAG_OBJECT, True, self.env)
        self.assertFalse((self.temp / 'oo7-overlay').exists())
        self.assertFalse((self.temp / 'release-handoff').exists())
        self.assertIn(f'remove {PREVIOUS}, retain {CURRENT}, add {TAG}', (self.temp / 'summary').read_text())

    def test_crates_exact_and_missing_unexpected_modified(self):
        lock = self.temp / 'Cargo.lock'
        write_lock(lock, {SHARED, NEW})
        expected = prepare.lock_crates(self.temp)
        cache = self.temp / 'dist'
        cache.mkdir()
        first = cache / SHARED
        second = cache / NEW
        for path in (first, second):
            path.write_text(path.name)
        text = crate_block(expected)
        prepare.verify_crates(cache, expected, text)
        with self.assertRaisesRegex(OverlayPolicyError, 'CRATES does not exactly match'):
            prepare.verify_crates(cache, expected, crate_block({SHARED}))
        second.unlink()
        with self.assertRaisesRegex(OverlayPolicyError, 'missing.*candidate'):
            prepare.verify_crates(cache, expected, text)
        second.write_text(second.name)
        (cache / OLD).touch()
        with self.assertRaisesRegex(OverlayPolicyError, 'unexpected.*previous'):
            prepare.verify_crates(cache, expected, text)
        (cache / OLD).unlink()
        first.write_text('tampered')
        with self.assertRaisesRegex(OverlayPolicyError, 'checksum mismatch.*shared'):
            prepare.verify_crates(cache, expected, text)

    def test_git_dependency_rejected(self):
        lock = self.temp / 'Cargo.lock'
        write_lock(lock, {SHARED})
        lock.write_text(lock.read_text().replace(prepare.REGISTRY, 'git+https://example.invalid/foo#123'))
        with self.assertRaisesRegex(OverlayPolicyError, 'Unsupported Git dependency.*shared'):
            prepare.lock_crates(self.temp)

    def test_changed_build_inputs_require_review(self):
        old, new = self.temp / 'old', self.temp / 'new'
        for directory, tag in ((old, CURRENT), (new, TAG)):
            directory.mkdir()
            (directory / 'Cargo.toml').write_text(SOURCE % tag +
                    f'\n[workspace.dependencies]\noo7 = {{ path = "client", version = "{tag}" }}\n')
        prepare.check_source_contract(old, new, CURRENT, TAG)
        (new / 'meson.build').touch()
        with self.assertRaisesRegex(OverlayPolicyError, 'owner review required: meson.build'):
            prepare.check_source_contract(old, new, CURRENT, TAG)

    def test_changed_license_requires_review_if_not_covered(self):
        ebuild_text = 'LICENSE="MIT Apache-2.0 BSD"\n'
        self.assertEqual(prepare.update_license(ebuild_text, 'MIT ISC', 'MIT ISC'), ebuild_text)
        self.assertEqual(prepare.update_license(ebuild_text, 'MIT BSD', '|| ( MIT Apache-2.0 )'),
                         'LICENSE="MIT\n\tApache-2.0"\n')
        with self.assertRaisesRegex(OverlayPolicyError, 'owner review required.*ISC'):
            prepare.update_license(ebuild_text, 'MIT BSD', 'MIT ISC')
