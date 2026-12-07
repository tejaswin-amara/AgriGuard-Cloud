#!/usr/bin/env python3
"""Generate grouped release notes and a semver bump from Conventional Commits."""
import argparse
import signal
import re
import subprocess
import sys

HDR = re.compile(r"^(?P<type>[a-z]+)(\((?P<scope>[^)]+)\))?(?P<bang>!)?: (?P<subject>.+)$")
GROUPS = [("breaking", "Breaking changes"), ("feat", "Features"), ("fix", "Bug fixes"), ("perf", "Performance"),
          ("security", "Security"), ("docs", "Documentation"), ("refactor", "Refactoring"), ("other", "Other")]

if hasattr(signal, "SIGPIPE"):
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)



def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=False).stdout


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--from", dest="since", help="start ref (default: last tag)")
    ap.add_argument("--to", default="HEAD")
    ap.add_argument("--version", help="current version, e.g. 1.4.2, to compute the next one")
    a = ap.parse_args()
    since = a.since or git("describe", "--tags", "--abbrev=0").strip()
    rng = f"{since}..{a.to}" if since else a.to
    raw = git("log", "--format=%h%x1f%s%x1f%b%x1e", rng)
    buckets = {k: [] for k, _ in GROUPS}
    for rec in filter(None, (r.strip("\n") for r in raw.split("\x1e"))):
        sha, subject, body = (rec.split("\x1f") + ["", ""])[:3]
        m = HDR.match(subject)
        if not m:
            buckets["other"].append((sha, subject))
            continue
        t, scope = m.group("type"), m.group("scope")
        line = (f"**{scope}:** " if scope else "") + m.group("subject")
        if m.group("bang") or "BREAKING CHANGE" in body:
            buckets["breaking"].append((sha, line))
        key = t if t in buckets else "other"
        if not (m.group("bang") and key == "other"):
            buckets[key].append((sha, line))
    bump = "major" if buckets["breaking"] else "minor" if buckets["feat"] else "patch" if buckets["fix"] or buckets["perf"] else "none"
    print(f"<!-- range: {rng or 'all'}; suggested bump: {bump} -->")
    if a.version and bump != "none":
        x, y, z = (int(p) for p in a.version.lstrip("v").split(".")[:3])
        nxt = {"major": (x + 1, 0, 0), "minor": (x, y + 1, 0), "patch": (x, y, z + 1)}[bump]
        print(f"## v{nxt[0]}.{nxt[1]}.{nxt[2]}\n")
    for key, title in GROUPS:
        if buckets[key]:
            print(f"### {title}")
            for sha, line in buckets[key]:
                print(f"- {line} ({sha})")
            print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
