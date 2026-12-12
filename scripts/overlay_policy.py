"""Policy helpers for the two-version oo7 overlay."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


Version = tuple[int, int, int]
VERSION_PATTERN = r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
EBUILD_PATTERN = re.compile(rf"oo7-{VERSION_PATTERN}\.ebuild")
VERSION_BLOCK_PATTERN = re.compile(
    r"(?P<start><!-- oo7-versions:start -->)"
    r".*?"
    r"(?P<end><!-- oo7-versions:end -->)",
    re.DOTALL,
)
README_PATHS = ("README.md", "README.en.md")
README_TABLE_LABELS = {
    "README.md": (
        "Пакет",
        "Назначение",
        "Текущий стабильный релиз",
        "Предыдущая версия для отката",
    ),
    "README.en.md": (
        "Package",
        "Purpose",
        "Current stable release",
        "Previous release for rollback",
    ),
}


class OverlayPolicyError(RuntimeError):
    """Raised when the overlay does not satisfy its release policy."""


@dataclass(frozen=True, order=True)
class StableEbuild:
    """A stable ebuild and its parsed version."""

    version: Version
    path: Path


@dataclass(frozen=True)
class OverlayState:
    """One initial release, or the current release and its fallback."""

    fallback: StableEbuild | None
    current: StableEbuild


def parse_version(value: str) -> Version:
    """Parse a strict X.Y.Z version string."""
    match = re.fullmatch(VERSION_PATTERN, value)
    if match is None:
        raise OverlayPolicyError(f"Not a stable oo7 version: {value}.")
    return tuple(map(int, match.groups()))


def version_text(version: Version) -> str:
    """Return a Version tuple in ebuild filename form."""
    return ".".join(map(str, version))


def stable_ebuilds(repository_root: Path) -> list[StableEbuild]:
    """Return only ebuilds whose names use the strict stable version format."""
    package_dir = repository_root / "app-crypt" / "oo7"
    ebuilds = []
    for path in package_dir.glob("oo7-*.ebuild"):
        match = EBUILD_PATTERN.fullmatch(path.name)
        if match is not None:
            ebuilds.append(StableEbuild(tuple(map(int, match.groups())), path))
    return sorted(ebuilds)


def overlay_state(repository_root: Path) -> OverlayState:
    """Validate the two-version policy and return fallback/current ebuilds."""
    ebuilds = stable_ebuilds(repository_root)
    if not 1 <= len(ebuilds) <= 2 or len(ebuilds) != len(list(
        (repository_root / "app-crypt/oo7").glob("*.ebuild")
    )):
        raise OverlayPolicyError(
            "Expected one or two stable oo7 ebuilds only, "
            f"found {len(ebuilds)}."
        )
    return OverlayState(fallback=ebuilds[0] if len(ebuilds) == 2 else None, current=ebuilds[-1])


def rendered_version_block(state: OverlayState, readme_name: str) -> str:
    """Render the version table for a supported localized README."""
    labels = README_TABLE_LABELS.get(readme_name)
    if labels is None:
        raise OverlayPolicyError(f"Unsupported localized README: {readme_name}.")
    rows = [
        "<!-- oo7-versions:start -->",
        f"| {labels[0]} | {labels[1]} |",
        "| --- | --- |",
        f"| `app-crypt/oo7-{version_text(state.current.version)}` | {labels[2]} |",
    ]
    if state.fallback:
        rows.append(f"| `app-crypt/oo7-{version_text(state.fallback.version)}` | {labels[3]} |")
    return "\n".join([*rows, "<!-- oo7-versions:end -->"])


def readme_matches_state(readme_path: Path, state: OverlayState) -> bool:
    """Check that the dedicated README version table matches the ebuild pair."""
    blocks = list(VERSION_BLOCK_PATTERN.finditer(readme_path.read_text(encoding="utf-8")))
    return len(blocks) == 1 and blocks[0].group() == rendered_version_block(state, readme_path.name)


def validate_overlay(repository_root: Path) -> OverlayState:
    """Validate the ebuild policy and localized README version tables."""
    state = overlay_state(repository_root)
    for readme_name in README_PATHS:
        readme_path = repository_root / readme_name
        if not readme_matches_state(readme_path, state):
            raise OverlayPolicyError(
                f"{readme_name} does not match the current/fallback oo7 ebuilds."
            )
    return state


def update_readme_versions(readme_path: Path, state: OverlayState) -> None:
    """Replace the dedicated README version table with the supplied state."""
    text = readme_path.read_text(encoding="utf-8")
    replacement, count = VERSION_BLOCK_PATTERN.subn(
        rendered_version_block(state, readme_path.name), text
    )
    if count != 1:
        raise OverlayPolicyError(
            "README.md must contain exactly one oo7 version table."
        )
    readme_path.write_text(replacement, encoding="utf-8")


if __name__ == "__main__":
    try:
        validate_overlay(Path.cwd())
    except (OverlayPolicyError, OSError) as error:
        raise SystemExit(str(error)) from error
    print("oo7 overlay policy: passed")
