#!/usr/bin/env python3
"""Single entry point: pipeline.py <subcommand> [args]. `route "<problem text>"` maps a task to problem classes."""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import load_json, SKILL_DIR  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
MAP = {"archetype": "detect_archetype.py", "gate": "run_gate.py", "db": "lint_migration.py", "motion": "scan_motion.py",
       "adopt": "check_dependency.py", "safety": "verify_agent_safety.py", "slo": "slo_calc.py", "dora": "dora_calc.py",
       "release": "release_notes.py", "debt": "debt_ledger.py", "ci": "check_pins.py", "log": "action_log.py", "docs": "check_docs.py",
       "doctor": "tool_doctor.py", "slugs": "verify_slugs.py", "pin": "pin_actions.py", "hooks": "install_hooks.py",
       "init": "init_project.py", "smoke": "smoke_tools.py"}


def route(text):
    classes = load_json(os.path.join(SKILL_DIR, "catalog", "classes.json"), {}).get("classes", [])
    t = text.lower()
    scored = []
    for c in classes:
        s = sum(2 if " " in k else 1 for k in c["keywords"] if re.search(r"(?<![a-z0-9])" + re.escape(k) + r"(?![a-z0-9])", t))
        if s:
            scored.append((s, c))
    scored.sort(key=lambda x: (-x[0], x[1]["id"]))
    if not scored:
        print("no class matched; ask one clarifying question")
        return 1
    for s, c in scored[:3]:
        print(f"{c['id']} (legacy {c['legacy']}) {c['name']}  score={s}\n    gate: {c['gate']}\n    read: references/playbooks/{c['id']}.md and " + ", ".join(f"references/{n}_*.md" for n in c["reference"].split(",")))
    return 0


def tools(arg):
    cat = load_json(os.path.join(SKILL_DIR, "catalog", "catalog.json"), {"tools": []})
    key = arg.lower()
    rows = [t for t in cat["tools"] if key == t["id"].lower() or key.upper() in t["classes"] or key == t["category"]]
    if not rows:
        print(f"nothing for '{arg}': use a class (C08), a category (security) or a tool id")
        return 1
    for t in rows:
        print(f"{t['id']} [{t.get('kind')}] https://github.com/{t['repo']}\n    install: {t.get('install') or '-'}\n    run:     {t.get('run')}\n    gate:    {t.get('gate') or '-'}   config: {t.get('config') or '-'}")
    return 0


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help", "list"):
        print("subcommands: route tools " + " ".join(sorted(MAP)) + "\nroute 'text' maps a task to problem classes; the others forward to scripts/")
        return 0
    cmd, rest = sys.argv[1], sys.argv[2:]
    if cmd == "route":
        return route(" ".join(rest))
    if cmd == "tools":
        return tools(" ".join(rest))
    if cmd not in MAP:
        print(f"unknown subcommand '{cmd}'", file=sys.stderr)
        return 2
    return subprocess.call([sys.executable, os.path.join(HERE, MAP[cmd])] + rest)


if __name__ == "__main__":
    sys.exit(main())
