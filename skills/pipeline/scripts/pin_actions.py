#!/usr/bin/env python3
"""Resolve mutable GitHub Action refs (tags, branches) to 40-character commit SHAs and rewrite them.
Uses `git ls-remote` (no API rate limit). Dry run by default; --write edits files. The trailing comment records the
most specific semver tag that points at the SHA, so Renovate and Dependabot can keep updating it.
Cooldown cannot be checked with ls-remote: review a new release's age yourself (see 06 adoption gate)."""
import argparse
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import walk, read, rel  # noqa: E402

USES = re.compile(r"^(\s*-?\s*uses:\s*)(['\"]?)([^\s'\"#@]+)@([^\s'\"#]+)(['\"]?)(\s*#.*)?$")
SHA = re.compile(r"^[0-9a-f]{40}$")
SEMVER = re.compile(r"^v?\d+\.\d+\.\d+$")
_CACHE = {}


def list_refs(owner_repo):
    if owner_repo not in _CACHE:
        p = subprocess.run(["git", "ls-remote", "--tags", "--heads", f"https://github.com/{owner_repo}"], capture_output=True, text=True, timeout=60, env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
        refs = {}
        for ln in p.stdout.splitlines():
            sha, ref = ln.split("\t") if "\t" in ln else ln.split()
            refs[ref] = sha
        _CACHE[owner_repo] = refs
    return _CACHE[owner_repo]


def resolve(owner_repo, ref):
    """Return (sha, best_semver_comment) or (None, reason)."""
    refs = list_refs(owner_repo)
    sha = refs.get(f"refs/tags/{ref}^{{}}") or refs.get(f"refs/tags/{ref}") or refs.get(f"refs/heads/{ref}")
    if not sha:
        return None, "ref not found"
    tags = []
    for r, s in refs.items():
        if not r.startswith("refs/tags/"):
            continue
        name = r[len("refs/tags/"):]
        peeled = name.endswith("^{}")
        name = name[:-3] if peeled else name
        target = refs.get(f"refs/tags/{name}^{{}}") or s
        if target == sha and SEMVER.match(name):
            tags.append(name)
    best = max(tags, key=lambda t: tuple(int(x) for x in t.lstrip("v").split("."))) if tags else ref
    return sha, best


def process(path, root, write):
    text = read(path)
    out, changes = [], []
    for i, ln in enumerate(text.splitlines(), 1):
        m = USES.match(ln)
        if not m:
            out.append(ln)
            continue
        pre, q1, target, ref, q2, comment = m.groups()
        if target.startswith("./") or target.startswith("docker://") or SHA.match(ref):
            out.append(ln)
            continue
        owner_repo = "/".join(target.split("/")[:2])
        sha, info = resolve(owner_repo, ref)
        if not sha:
            changes.append((rel(path, root), i, f"{target}@{ref}", "UNRESOLVED", info))
            out.append(ln)
            continue
        new = f"{pre}{q1}{target}@{sha}{q2}" + (comment if comment else f" # {info}")
        changes.append((rel(path, root), i, f"{target}@{ref}", sha[:12], info))
        out.append(new)
    if write and any(c[3] != "UNRESOLVED" for c in changes):
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(out) + ("\n" if text.endswith("\n") else ""))
    return changes


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("path", nargs="?", default=".")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--any-yaml", action="store_true", help="scan every YAML file under the path (for workflow template folders)")
    a = ap.parse_args()
    files = [f for f in walk(a.path, max_depth=8) if f.replace(os.sep, "/").endswith((".yml", ".yaml")) and (a.any_yaml or "/.github/workflows/" in f.replace(os.sep, "/") or "/.github/actions/" in f.replace(os.sep, "/"))]
    allc = []
    for f in files:
        allc += process(f, a.path, a.write)
    for file, line, was, sha, info in allc:
        print(f"{'PINNED' if sha != 'UNRESOLVED' else 'UNRESOLVED':10} {file}:{line} {was} -> {sha} ({info})")
    bad = [c for c in allc if c[3] == "UNRESOLVED"]
    print(f"{len(allc) - len(bad)} resolvable, {len(bad)} unresolved" + ("" if a.write else " (dry run; use --write)"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
