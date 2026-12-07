#!/usr/bin/env python3
"""Report which catalog tools are installed, and which gate tools are missing for a project. Read-only."""
import argparse
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import load_json, SKILL_DIR  # noqa: E402
from detect_archetype import detect  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("path", nargs="?", default=".")
    ap.add_argument("--class", dest="cls", help="limit to a problem class, e.g. C08")
    ap.add_argument("--all", action="store_true", help="inventory every catalog tool, not just this project's gates")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    cat = load_json(os.path.join(SKILL_DIR, "catalog", "catalog.json"), {"tools": []})
    gates = load_json(os.path.join(SKILL_DIR, "catalog", "gates.json"), {})
    by_id = {t["id"]: t for t in cat["tools"]}
    by_bin = {}
    for t in cat["tools"]:
        if t.get("bin"):
            by_bin.setdefault(t["bin"], t)
    det = detect(a.path)
    archs = [x["name"] for x in det["archetypes"]]
    plan = list(gates.get("common", []))
    for ar in archs:
        plan += gates.get("archetypes", {}).get(ar, [])
    need = {}
    for g in plan:
        tool = g.get("tool")
        if tool:
            need.setdefault(tool, []).append((g["id"], g.get("required", False)))
    rows = []
    if a.all:
        for t in cat["tools"]:
            if a.cls and a.cls not in t["classes"]:
                continue
            if t.get("bin"):
                rows.append({"id": t["id"], "bin": t["bin"], "installed": bool(shutil.which(t["bin"])), "install": t.get("install")})
    else:
        for tool, gs in sorted(need.items()):
            entry = by_bin.get(tool) or next((t for t in cat["tools"] if t.get("bin") == tool), None)
            if a.cls and entry and a.cls not in entry["classes"]:
                continue
            rows.append({"id": entry["id"] if entry else tool, "bin": tool, "installed": bool(shutil.which(tool)),
                         "required_by": [g for g, r in gs if r], "optional_for": [g for g, r in gs if not r],
                         "install": entry.get("install") if entry else None})
    if a.json:
        print(json.dumps({"archetypes": archs, "tools": rows}, indent=2))
        return 0
    have = [r for r in rows if r["installed"]]
    miss = [r for r in rows if not r["installed"]]
    print(f"archetypes: {', '.join(archs) or 'unknown'}   installed {len(have)}/{len(rows)}")
    for r in miss:
        need_txt = f" (required by {', '.join(r['required_by'])})" if r.get("required_by") else ""
        print(f"MISSING {r['bin']:18} install: {r['install'] or 'see docs'}{need_txt}")
    return 1 if any(r.get("required_by") for r in miss) else 0


if __name__ == "__main__":
    sys.exit(main())
