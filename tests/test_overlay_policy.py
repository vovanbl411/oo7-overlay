from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


SCRIPTS_DIRECTORY = str(Path(__file__).parents[1] / "scripts")
if SCRIPTS_DIRECTORY not in sys.path:
    sys.path.insert(0, SCRIPTS_DIRECTORY)

from overlay_policy import OverlayPolicyError, overlay_state, rendered_version_block, stable_ebuilds, validate_overlay


def create_overlay(root: Path, versions: tuple[str, ...], *, readme_versions=None) -> None:
    package_dir = root / "app-crypt" / "oo7"
    package_dir.mkdir(parents=True)
    for version in versions:
        (package_dir / f"oo7-{version}.ebuild").touch()
    for name in ("README.md", "README.en.md"):
        state = overlay_state(root) if readme_versions is None else None
        (root / name).write_text(rendered_version_block(state, name) if state else "outdated\n")


class OverlayPolicyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)

    def tearDown(self) -> None:
        self.directory.cleanup()

    def test_policy_accepts_exactly_two_stable_ebuilds(self) -> None:
        create_overlay(self.root, ("5.0.1", "5.1.0"))

        state = validate_overlay(self.root)

        self.assertEqual(state.current.version, (5, 1, 0))
        self.assertEqual(state.fallback.version, (5, 0, 1))

    def test_policy_accepts_one_stable_ebuild(self) -> None:
        create_overlay(self.root, ("5.1.0",))
        self.assertIsNone(validate_overlay(self.root).fallback)

    def test_policy_rejects_three_stable_ebuilds(self) -> None:
        create_overlay(
            self.root,
            ("5.0.1", "5.1.0", "5.2.0"),
            readme_versions=("5.2.0", "5.1.0"),
        )

        with self.assertRaises(OverlayPolicyError):
            validate_overlay(self.root)

    def test_stable_ebuilds_ignore_live_and_prerelease_names(self) -> None:
        create_overlay(
            self.root,
            ("5.0.1", "5.1.0", "9999", "5.2.0_alpha1", "5.2.0_beta1", "5.2.0_rc1"),
            readme_versions=("5.1.0", "5.0.1"),
        )

        versions = [ebuild.version for ebuild in stable_ebuilds(self.root)]

        self.assertEqual(versions, [(5, 0, 1), (5, 1, 0)])
        with self.assertRaises(OverlayPolicyError):
            validate_overlay(self.root)

    def test_policy_rejects_readme_that_contradicts_ebuilds(self) -> None:
        create_overlay(self.root, ("5.0.1", "5.1.0"), readme_versions=("5.2.0", "5.1.0"))

        with self.assertRaises(OverlayPolicyError):
            validate_overlay(self.root)

    def test_policy_rejects_english_readme_that_contradicts_ebuilds(self) -> None:
        create_overlay(self.root, ("5.0.1", "5.1.0"))
        (self.root / "README.en.md").write_text(
            "<!-- oo7-versions:start -->\n"
            "| `app-crypt/oo7-5.2.0` | Current |\n"
            "| `app-crypt/oo7-5.1.0` | Fallback |\n"
            "<!-- oo7-versions:end -->\n",
            encoding="utf-8",
        )

        with self.assertRaises(OverlayPolicyError):
            validate_overlay(self.root)
