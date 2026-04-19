#!/usr/bin/env python3
"""check_docs_sync.py — verify render.py and skill.md agree on documented contracts.

Currently checks:
  - Cross-thread pattern rules: render.py's _CROSS_THREAD_RULES table vs
    skill.md's "Cross-thread pattern rules" table in §"Signal catalog".

Exit 0 on full sync, 1 on drift. Prints a diff naming entries present in one
source but missing from the other.

Usage:
    python src/check_docs_sync.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

# Script lives in scripts/ but operates on src/ — resolve that once here
# so both the sys.path insert (for importing render) and the SKILL_MD lookup
# point at the same canonical src/ directory regardless of CWD.
_SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

import render  # noqa: E402  — after sys.path tweak


SKILL_MD = _SRC_DIR / "skill.md"


def _rules_from_render() -> list[str]:
    """Extract rule names from render._CROSS_THREAD_RULES (first tuple element)."""
    rules = getattr(render, "_CROSS_THREAD_RULES", None)
    if not isinstance(rules, list):
        raise SystemExit("render.py:_CROSS_THREAD_RULES not found or not a list")
    names: list[str] = []
    for i, entry in enumerate(rules):
        if not isinstance(entry, tuple) or len(entry) < 1 or not isinstance(entry[0], str):
            raise SystemExit(f"render.py:_CROSS_THREAD_RULES[{i}] is malformed")
        names.append(entry[0])
    return names


def _rules_from_skill_md() -> list[str]:
    """Extract rule names from the cross-thread rules table in skill.md.

    The table is identified by its exact header row `| Rule name | Triggers when |`.
    Rule names sit in the first column. Table ends at the first non-table line.
    """
    if not SKILL_MD.exists():
        raise SystemExit(f"skill.md not found at {SKILL_MD}")
    lines = SKILL_MD.read_text(encoding="utf-8").splitlines()
    header_re = re.compile(r"^\|\s*Rule name\s*\|\s*Triggers when\s*\|\s*$")
    i = 0
    while i < len(lines) and not header_re.match(lines[i]):
        i += 1
    if i == len(lines):
        raise SystemExit("skill.md: could not find '| Rule name | Triggers when |' table header")
    # Skip header + separator row.
    i += 2
    names: list[str] = []
    row_re = re.compile(r"^\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*$")
    while i < len(lines):
        line = lines[i]
        if not line.startswith("|"):
            break
        m = row_re.match(line)
        if not m:
            break
        names.append(m.group(1).strip())
        i += 1
    return names


def main() -> int:
    render_names = _rules_from_render()
    doc_names = _rules_from_skill_md()

    render_set = set(render_names)
    doc_set = set(doc_names)

    missing_in_doc = [n for n in render_names if n not in doc_set]
    missing_in_render = [n for n in doc_names if n not in render_set]

    if not missing_in_doc and not missing_in_render and render_names == doc_names:
        print(f"cross-thread rules: in sync ({len(render_names)} rules)")
        return 0

    print("cross-thread rules: DRIFT DETECTED\n")
    if missing_in_doc:
        print(f"  Present in render.py:_CROSS_THREAD_RULES but missing from skill.md table:")
        for n in missing_in_doc:
            print(f"    - {n!r}")
        print()
    if missing_in_render:
        print(f"  Present in skill.md table but missing from render.py:_CROSS_THREAD_RULES:")
        for n in missing_in_render:
            print(f"    - {n!r}")
        print()
    # Order check only when both sets match — otherwise the set diff is the dominant signal.
    if render_set == doc_set and render_names != doc_names:
        print(f"  Same names, different order. render.py order:")
        for n in render_names:
            print(f"    - {n}")
        print(f"  skill.md order:")
        for n in doc_names:
            print(f"    - {n}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
