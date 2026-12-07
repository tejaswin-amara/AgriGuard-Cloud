#!/usr/bin/env python3
"""Validate the skill's documentation: relative links, SKILL.md frontmatter, banned patterns, JSON validity, generated-doc drift."""
import argparse
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import walk, read, finding, report, rel, SKILL_DIR  # noqa: E402

LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")
BANNED = [(re.compile(r"\\ge\b|\\le\b"), "raw LaTeX outside math delimiters; use $\\geq$ or the unicode sign"),
          (re.compile(r"[A-Za-z]:[\\/]Users[\\/]"), "personal absolute path"),
          (re.compile(r"\bSection\s+[0-9]+(\.[0-9]+)?\b(?!\s+of)"), "legacy 'Section N' reference; link to the reference file instead")]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("path", nargs="?", default=SKILL_DIR)
    ap.add_argument("--format", choices=("text", "json"), default="text")
    a = ap.parse_args()
    root = a.path
    if os.path.isdir(os.path.join(root, "skills", "pipeline")):
        root = os.path.join(root, "skills", "pipeline")
    out = []
    for p in walk(root, max_depth=6):
        name = rel(p, root)
        t = read(p)
        if p.endswith(".json"):
            try:
                json.loads(t)
            except ValueError as e:
                out.append(finding("D001", "high", name, None, f"invalid JSON: {e}"))
        if not p.endswith(".md"):
            continue
        for m in LINK.finditer(t):
            tgt = m.group(1).split("#")[0]
            if not tgt or re.match(r"[a-z]+:", tgt):
                continue
            if not os.path.exists(os.path.normpath(os.path.join(os.path.dirname(p), tgt))):
                out.append(finding("D002", "high", name, t.count("\n", 0, m.start()) + 1, f"broken link: {tgt}"))
        if "allow-examples" not in t and "templates/" not in name:
            for rx, why in BANNED:
                for m in rx.finditer(t):
                    out.append(finding("D003", "medium", name, t.count("\n", 0, m.start()) + 1, why))
    sk = os.path.join(root, "SKILL.md")
    if os.path.exists(sk):
        fm = re.match(r"---\n(.*?)\n---", read(sk), re.S)
        if not fm:
            out.append(finding("D004", "high", "SKILL.md", 1, "missing YAML frontmatter"))
        else:
            nm = re.search(r"^name:\s*(\S+)", fm.group(1), re.M)
            ds = re.search(r"^description:\s*(.+)", fm.group(1), re.M)
            if not nm or nm.group(1) != os.path.basename(root.rstrip("/")):
                out.append(finding("D004", "high", "SKILL.md", 1, "frontmatter name must match the skill directory name"))
            if not ds or len(ds.group(1)) > 1024:
                out.append(finding("D004", "high", "SKILL.md", 1, "description missing or longer than 1024 characters"))
    r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_docs.py"), "--check"], capture_output=True, text=True)
    if r.returncode:
        out.append(finding("D005", "high", "references/", None, r.stdout.strip() or "generated docs drifted", "python scripts/build_docs.py"))
    return report(out, a.format, "docs check", "medium")


if __name__ == "__main__":
    sys.exit(main())
