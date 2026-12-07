#!/usr/bin/env bash
# Creates one GitHub issue per open backlog item. Requires the GitHub CLI (gh auth login).
# Usage: scripts/create-issues.sh [--dry-run]
set -euo pipefail
cd "$(dirname "$0")/.."
DRY=0; [ "${1:-}" = "--dry-run" ] && DRY=1
python3 - "$DRY" <<'PY'
import re, subprocess, sys
dry = sys.argv[1] == "1"
milestone = None
for line in open("docs/cdis/BACKLOG.md", encoding="utf-8"):
    m = re.match(r"## (.+)", line)
    if m:
        milestone = m.group(1).strip()
        continue
    m = re.match(r"- \[ \] (\S+) (.+?)(?: \(([SML])\))?(?: ((?:`[^`]+` ?)+))?\s*$", line)
    if not m:
        continue
    key, title, size, labels = m.groups()
    labels = [l.strip("`") for l in (labels or "").split()]
    cmd = ["gh", "issue", "create", "--title", f"{key}: {title}", "--body",
           f"Backlog item {key} ({milestone}). Size: {size or 'n/a'}. See docs/cdis/04-IMPLEMENTATION-PLAN.md."]
    for l in labels:
        cmd += ["--label", l]
    print(" ".join(cmd) if dry else subprocess.run(cmd, check=True, capture_output=True, text=True).stdout.strip())
PY
