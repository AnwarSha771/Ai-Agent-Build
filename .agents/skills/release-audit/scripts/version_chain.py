#!/usr/bin/env python3
"""Scan a releases directory and print release entries in strict SemVer order."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SEMVER_PATTERN = re.compile(
    r"v?(?P<major>0|[1-9]\d*)\.(?P<minor>0|[1-9]\d*)\.(?P<patch>0|[1-9]\d*)"
    r"(?:-(?P<prerelease>[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"
    r"(?:\+(?P<build>[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"
)


@dataclass(frozen=True)
class ReleaseEntry:
    """Represents a parsed semantic-versioned release artifact."""

    version: str
    major: int
    minor: int
    patch: int
    prerelease: str
    path: str
    filename: str

    def sort_key(self) -> tuple[int, int, int, int, tuple[tuple[int, int | str], ...]]:
        """Return a SemVer 2.0.0 compliant sort key."""
        if not self.prerelease:
            # Stable releases have higher precedence than pre-releases of the same X.Y.Z.
            return (self.major, self.minor, self.patch, 1, ())

        pre_parts: list[tuple[int, int | str]] = []
        for token in self.prerelease.split("."):
            if token.isdigit():
                pre_parts.append((0, int(token)))
            else:
                pre_parts.append((1, token))
        return (self.major, self.minor, self.patch, 0, tuple(pre_parts))


def parse_version_string(raw: str) -> tuple[int, int, int, str, str] | None:
    """Extract normalized version components from a filename or version string."""
    match = SEMVER_PATTERN.search(raw)
    if not match:
        return None

    major = int(match.group("major"))
    minor = int(match.group("minor"))
    patch = int(match.group("patch"))
    prerelease = match.group("prerelease") or ""

    normalized = f"v{major}.{minor}.{patch}"
    if prerelease:
        normalized = f"{normalized}-{prerelease}"
    return (major, minor, patch, prerelease, normalized)


def collect_releases(directory: Path) -> list[ReleaseEntry]:
    """Scan a directory for release files and return them sorted by SemVer."""
    if not directory.exists():
        raise FileNotFoundError(f"Releases directory not found: {directory}")
    if not directory.is_dir():
        raise NotADirectoryError(f"Expected a directory path, got: {directory}")

    entries: list[ReleaseEntry] = []
    for item in directory.iterdir():
        if not item.is_file():
            continue
        parsed = parse_version_string(item.stem)
        if parsed is None:
            continue
        major, minor, patch, prerelease, normalized = parsed
        entries.append(
            ReleaseEntry(
                version=normalized,
                major=major,
                minor=minor,
                patch=patch,
                prerelease=prerelease,
                path=item.as_posix(),
                filename=item.name,
            )
        )

    entries.sort(key=lambda entry: (entry.sort_key(), entry.filename))
    return entries


def slice_chain(
    entries: list[ReleaseEntry],
    from_version: str | None,
    to_version: str | None,
) -> list[ReleaseEntry]:
    """Filter an ordered release list to an inclusive [from_version, to_version] range."""
    if not from_version and not to_version:
        return entries

    start_idx = 0
    end_idx = len(entries) - 1

    if from_version:
        parsed_from = parse_version_string(from_version)
        if parsed_from is None:
            raise ValueError(f"Invalid --from version: {from_version}")
        target_from = parsed_from[4]
        matches = [i for i, e in enumerate(entries) if e.version == target_from]
        if not matches:
            raise ValueError(f"Base version {target_from} not found in release chain.")
        start_idx = matches[0]

    if to_version:
        parsed_to = parse_version_string(to_version)
        if parsed_to is None:
            raise ValueError(f"Invalid --to version: {to_version}")
        target_to = parsed_to[4]
        matches = [i for i, e in enumerate(entries) if e.version == target_to]
        if not matches:
            raise ValueError(f"Target version {target_to} not found in release chain.")
        end_idx = matches[-1]

    if start_idx > end_idx:
        raise ValueError(
            f"Base version ({entries[start_idx].version}) is newer than target version "
            f"({entries[end_idx].version})."
        )

    return entries[start_idx : end_idx + 1]


def build_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser."""
    parser = argparse.ArgumentParser(
        description="Resolve release artifacts in strict semantic version order."
    )
    parser.add_argument(
        "path",
        nargs="?",
        default="releases",
        help="Path to the releases directory (default: ./releases).",
    )
    parser.add_argument(
        "--from",
        dest="from_version",
        default=None,
        help="Optional inclusive base version (e.g. v0.0.1).",
    )
    parser.add_argument(
        "--to",
        dest="to_version",
        default=None,
        help="Optional inclusive target version (e.g. v1.0.1).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output the ordered version chain as JSON.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the semantic version chain resolver CLI."""
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        entries = collect_releases(Path(args.path))
        if not entries:
            print(f"Error: No semantic version release files found in '{args.path}'.", file=sys.stderr)
            return 1
        chain = slice_chain(entries, args.from_version, args.to_version)
    except (FileNotFoundError, NotADirectoryError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        payload = {
            "count": len(chain),
            "chain": [e.version for e in chain],
            "releases": [asdict(e) for e in chain],
        }
        print(json.dumps(payload, indent=2))
        return 0

    print(f"Ordered Version Chain ({len(chain)} releases):")
    print(" -> ".join(e.version for e in chain))
    print()
    for index, entry in enumerate(chain, start=1):
        print(f"{index}. {entry.version}\t{entry.path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
