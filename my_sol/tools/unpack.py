#!/usr/bin/env python3
"""Extract embedded sources from solution.json back to the filesystem.

Each ``sources[]`` item with ``path`` and ``content`` is written under the
destination directory, preserving nested paths. Paths must stay inside that
directory (``..`` / absolute paths are rejected).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def target_under_root(dest_root: Path, rel_posix: str) -> Path:
    """Resolve ``dest_root / rel_posix`` and ensure it stays under ``dest_root``."""
    if not rel_posix or rel_posix.startswith("/"):
        raise ValueError(f"invalid path (must be relative): {rel_posix!r}")
    root = dest_root.resolve()
    candidate = (root / rel_posix).resolve()
    try:
        candidate.relative_to(root)
    except ValueError as e:
        raise ValueError(f"path escapes destination directory: {rel_posix!r}") from e
    return candidate


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.strip())
    parser.add_argument(
        "--json",
        type=Path,
        default=Path.cwd() / "solution.json",
        help="solution.json path (default: ./solution.json under current directory)",
    )
    parser.add_argument(
        "--path",
        type=Path,
        default=None,
        metavar="DIR",
        help="output directory (default: current directory)",
    )
    args = parser.parse_args()

    json_path = args.json.expanduser().resolve()
    dest_root = (
        args.path.expanduser().resolve()
        if args.path is not None
        else Path.cwd().resolve()
    )

    if not json_path.is_file():
        print(f"error: JSON file not found: {json_path}", file=sys.stderr)
        sys.exit(1)

    try:
        with json_path.open(encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        print(f"error: cannot read JSON {json_path}: {e}", file=sys.stderr)
        sys.exit(1)

    if not isinstance(data, dict):
        print("error: root JSON value must be an object", file=sys.stderr)
        sys.exit(1)

    sources = data.get("sources")
    if sources is None:
        print('warning: no "sources" key in JSON; nothing to unpack', file=sys.stderr)
        sys.exit(0)
    if not isinstance(sources, list):
        print('error: "sources" must be a JSON array', file=sys.stderr)
        sys.exit(1)

    dest_root.mkdir(parents=True, exist_ok=True)

    written = 0
    skipped = 0
    for i, entry in enumerate(sources):
        if not isinstance(entry, dict):
            print(f"warning: sources[{i}] is not an object; skipped", file=sys.stderr)
            skipped += 1
            continue
        rel = entry.get("path")
        content = entry.get("content")
        if not isinstance(rel, str):
            print(f"warning: sources[{i}] missing string path; skipped", file=sys.stderr)
            skipped += 1
            continue
        if not isinstance(content, str):
            print(f"warning: sources[{i}] missing string content; skipped", file=sys.stderr)
            skipped += 1
            continue
        try:
            out_path = target_under_root(dest_root, rel)
        except ValueError as e:
            print(f"error: {e}", file=sys.stderr)
            sys.exit(1)
        try:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(content, encoding="utf-8")
        except OSError as e:
            print(f"error: cannot write {out_path}: {e}", file=sys.stderr)
            sys.exit(1)
        written += 1

    print(f"unpacked {written} file(s) to {dest_root}")
    if skipped:
        print(f"skipped {skipped} entr(y/ies)", file=sys.stderr)


if __name__ == "__main__":
    main()
