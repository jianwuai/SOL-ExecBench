#!/usr/bin/env python3
"""Pack local file(s) into solution.json under ``sources``.

- ``python3 pack.py``: embed ``./kernel.cu`` as ``path``: ``kernel.cu``;
  append ``{"path","content"}`` if missing, else overwrite ``content``.
- ``python3 pack.py --path <file|dir>``: embed file(s); ``path`` keys are
  POSIX paths relative to the parent of a single file, or relative to a
  directory root when packing recursively.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _read_utf8(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def collect_updates(path_arg: Path) -> list[tuple[str, str]]:
    """Return ``(json_path, content)`` pairs for a file or directory."""
    p = path_arg.expanduser().resolve()
    if not p.exists():
        raise FileNotFoundError(p)
    if p.is_file():
        root = p.parent
        rel = p.relative_to(root).as_posix()
        return [(rel, _read_utf8(p))]
    if p.is_dir():
        pairs: list[tuple[str, str]] = []
        for f in sorted(p.rglob("*")):
            if f.is_file():
                rel = f.relative_to(p).as_posix()
                pairs.append((rel, _read_utf8(f)))
        return pairs
    raise ValueError(f"not a file or directory: {p}")


def upsert_sources(data: dict, updates: list[tuple[str, str]]) -> None:
    """Merge ``updates`` into ``data['sources']`` by matching ``path``."""
    sources = data.get("sources")
    if sources is None:
        data["sources"] = []
        sources = data["sources"]
    if not isinstance(sources, list):
        raise TypeError('"sources" must be a JSON array')

    index_by_path: dict[str, int] = {}
    for i, entry in enumerate(sources):
        if isinstance(entry, dict):
            key = entry.get("path")
            if isinstance(key, str) and key not in index_by_path:
                index_by_path[key] = i

    for rel, content in updates:
        if rel in index_by_path:
            i = index_by_path[rel]
            entry = sources[i]
            if not isinstance(entry, dict):
                sources[i] = {"path": rel, "content": content}
            else:
                entry["path"] = rel
                entry["content"] = content
        else:
            sources.append({"path": rel, "content": content})
            index_by_path[rel] = len(sources) - 1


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
        metavar="PATH",
        help="file or directory to pack; omit to pack ./kernel.cu as kernel.cu",
    )
    args = parser.parse_args()

    json_path = args.json.expanduser().resolve()

    if args.path is None:
        kernel = Path.cwd() / "kernel.cu"
        if not kernel.is_file():
            print(f"error: default source not found: {kernel}", file=sys.stderr)
            sys.exit(1)
        try:
            updates = [("kernel.cu", _read_utf8(kernel))]
        except OSError as e:
            print(f"error: cannot read {kernel}: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        try:
            updates = collect_updates(args.path)
        except FileNotFoundError as e:
            print(f"error: path not found: {e}", file=sys.stderr)
            sys.exit(1)
        except (OSError, ValueError) as e:
            print(f"error: {e}", file=sys.stderr)
            sys.exit(1)
        if not updates:
            print("error: no files to pack (empty directory?)", file=sys.stderr)
            sys.exit(1)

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

    try:
        upsert_sources(data, updates)
    except TypeError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)

    try:
        with json_path.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
    except OSError as e:
        print(f"error: cannot write {json_path}: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
