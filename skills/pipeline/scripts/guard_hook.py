#!/usr/bin/env python3
# pipeline-safety: allow-examples
"""PreToolUse guard for coding agents (Claude Code hook protocol: JSON on stdin, exit 2 blocks).
Deterministic enforcement of guardrails outside the model. Human override: PIPELINE_GUARD_ALLOW=G003,G005"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from action_log import log_event  # noqa: E402

LOCKFILES = {"package-lock.json", "pnpm-lock.yaml", "yarn.lock", "uv.lock", "poetry.lock", "Cargo.lock", "go.sum", "Gemfile.lock", "bun.lockb", "composer.lock"}
BASH_RULES = [
    ("G001", r"--no-verify\b|\bgit\s+commit\b[^\n]*\s-n\b", "bypassing hooks (--no-verify) is forbidden"),
    ("G002", r"\bgit\s+push\b[^\n]*(--force\b|\s-f\b)(?!-with-lease)[^\n]*\b(main|master|trunk|release)\b|\bgit\s+push\b[^\n]*\s\+(main|master)\b", "force-push to a shared branch"),
    ("G003", r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*\s+(-[a-zA-Z]+\s+)*(~|/|\$HOME|\"\$HOME\"|\*|\.\s*$)", "recursive delete of home, root or cwd"),
    ("G004", r"(curl|wget)[^\n|]*\|\s*(sudo\s+)?(ba)?sh\b", "pipe-to-shell install; download, verify, then run"),
    ("G005", r"\bgit\s+reset\s+--hard\b|\bgit\s+clean\s+-[a-z]*f|\bgit\s+checkout\s+--\s+\.", "discards uncommitted work; confirm blast radius with the user"),
    ("G006", r"\b(printenv|env)\b\s*(\||$|;)|\bcat\s+[^\n|;&]*\.env\b|\becho\s+\$\{?[A-Z_]*(KEY|TOKEN|SECRET|PASSWORD)", "would print secrets"),
    ("G007", r"\bchmod\s+-R\s+777\b|\bmkfs\b|\bdd\s+if=.*\sof=/dev/", "destructive or over-permissive system command"),
    ("G008", r"\b(terraform|tofu)\s+(apply|destroy)\b|\bkubectl\s+(apply|delete|rollout)\b[^\n]*--context[= ]\S*prod|\bhelm\s+(upgrade|install|uninstall)\b[^\n]*prod", "Tier 5 production change is human-only"),
    ("G009", r"\bnpm\s+publish\b|\bcargo\s+publish\b|\btwine\s+upload\b|\bgh\s+release\s+create\b|\bgit\s+push\b[^\n]*--tags\b", "Tier 4 release action needs explicit approval"),
]


def decide(tool, ti):
    allow = set(filter(None, os.environ.get("PIPELINE_GUARD_ALLOW", "").split(",")))
    hits = []
    if tool == "Bash":
        cmd = str(ti.get("command", ""))
        for rid, rx, why in BASH_RULES:
            if re.search(rx, cmd):
                hits.append((rid, why))
    elif tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        path = str(ti.get("file_path") or ti.get("notebook_path") or "")
        base = os.path.basename(path)
        if base in LOCKFILES:
            hits.append(("G010", f"{base} is generated; edit the manifest and regenerate with the package manager"))
        if re.search(r"(^|/)\.env($|\.)", path) and not path.endswith((".example", ".sample", ".template")):
            hits.append(("G011", "never write secrets files; reference variables by name"))
    return [(r, w) for r, w in hits if r not in allow]


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    tool = data.get("tool_name", "")
    ti = data.get("tool_input") or {}
    hits = decide(tool, ti)
    target = ti.get("command") or ti.get("file_path") or ""
    try:
        log_event(1, f"{tool}", target, "blocked" if hits else "ok", note=";".join(r for r, _ in hits))
    except OSError:
        pass
    if hits:
        for rid, why in hits:
            print(f"pipeline guard {rid}: {why}. Stop, explain to the user, and ask for explicit approval. "
                  f"(A human can override with PIPELINE_GUARD_ALLOW={rid}.)", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
