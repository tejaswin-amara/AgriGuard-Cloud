#!/usr/bin/env python3
"""Merge the pipeline guard hook into a project's .claude/settings.json idempotently. Dry run by default."""
import argparse
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import load_json, SKILL_DIR  # noqa: E402

MARK = "guard_hook.py"


def merge(settings, template, script_path=None):
    s = json.loads(json.dumps(settings))
    entries = s.setdefault("hooks", {}).setdefault("PreToolUse", [])
    for entry in template["hooks"]["PreToolUse"]:
        entry = json.loads(json.dumps(entry))
        if script_path:
            for h in entry["hooks"]:
                h["command"] = f'python3 "{script_path}"'
        if any(MARK in h.get("command", "") for e in entries for h in e.get("hooks", [])):
            continue
        entries.append(entry)
    return s


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("project", nargs="?", default=".")
    ap.add_argument("--script-path", help="absolute path to guard_hook.py when the skill is installed elsewhere")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    target = os.path.join(a.project, ".claude", "settings.json")
    existing = load_json(target, {}) if os.path.exists(target) else {}
    if os.path.exists(target) and not isinstance(existing, dict):
        print("existing settings.json is not a JSON object; refusing to touch it", file=sys.stderr)
        return 2
    template = load_json(os.path.join(SKILL_DIR, "templates", "claude-hooks.json"))
    merged = merge(existing, template, a.script_path)
    if merged == existing:
        print("guard hook already installed; nothing to do")
        return 0
    print(json.dumps(merged, indent=2))
    if not a.write:
        print(f"\n(dry run) would write {target}; add --write", file=sys.stderr)
        return 0
    os.makedirs(os.path.dirname(target), exist_ok=True)
    if os.path.exists(target):
        shutil.copy(target, target + ".bak")
    with open(target, "w", encoding="utf-8") as fh:
        json.dump(merged, fh, indent=2)
        fh.write("\n")
    print(f"wrote {target}" + (" (backup: settings.json.bak)" if os.path.exists(target + ".bak") else ""), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
