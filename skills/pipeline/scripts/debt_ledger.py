#!/usr/bin/env python3
"""Harvest deliberate `shortcut:` markers into a ledger so 'later' does not become 'never'."""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import walk, read, rel  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("path", nargs="?", default=".")
    ap.add_argument("--word", default="shortcut")
    ap.add_argument("--format", choices=("md", "json"), default="md")
    a = ap.parse_args()
    rx = re.compile(r"(?:#|//|/\*|<!--|--|;)\s*" + re.escape(a.word) + r":\s*(.+?)\s*(?:\*/|-->)?$", re.I)
    rows = []
    for p in walk(a.path, max_depth=10):
        if os.path.splitext(p)[1].lower() in {".png", ".jpg", ".gif", ".zip", ".lock", ".svg", ".ico", ".woff", ".woff2"}:
            continue
        for i, ln in enumerate(read(p, 500_000).splitlines(), 1):
            m = rx.search(ln)
            if m:
                rows.append({"file": rel(p, a.path), "line": i, "note": m.group(1)})
    if a.format == "json":
        import json
        print(json.dumps(rows, indent=2))
    else:
        print(f"# Shortcut ledger ({len(rows)})\n\n| Where | Revisit when |\n| :-- | :-- |")
        for r in rows:
            print(f"| `{r['file']}:{r['line']}` | {r['note']} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
