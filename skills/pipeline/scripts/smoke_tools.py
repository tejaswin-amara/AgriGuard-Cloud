#!/usr/bin/env python3
"""Smoke-test catalog commands and config templates against the real tools.
Each case builds a tiny fixture, copies the shipped config template, runs the command and checks that a good
fixture passes and a bad one fails. Tools that are not installed are skipped. Runs only fixed commands from
catalog/smoke.json inside a temporary directory."""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import load_json, SKILL_DIR  # noqa: E402


def version_of(binary):
    for flag in ("--version", "version", "-V"):
        try:
            p = subprocess.run([binary, flag], capture_output=True, text=True, timeout=20)
        except (OSError, subprocess.TimeoutExpired):
            return "?"
        out = (p.stdout + p.stderr).strip().splitlines()
        if p.returncode == 0 and out:
            return out[0][:60]
    return "?"


def run_case(c):
    exe = c["tool"]
    if not shutil.which(exe):
        return "SKIPPED", f"{exe} not installed", ""
    with tempfile.TemporaryDirectory() as d:
        for name, text in c.get("files", {}).items():
            p = os.path.join(d, name)
            os.makedirs(os.path.dirname(p) or d, exist_ok=True)
            with open(p, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        for name in c.get("copy", []):
            for sub in ("templates/tools", "templates"):
                src = os.path.join(SKILL_DIR, sub, name)
                if os.path.exists(src):
                    dst = os.path.join(d, c.get("copy_as", {}).get(name, name))
                    os.makedirs(os.path.dirname(dst) or d, exist_ok=True)
                    shutil.copy(src, dst)
                    break
            else:
                return "FAIL", f"template {name} not found", ""
        for pre in c.get("setup", []):
            subprocess.run(pre, cwd=d, capture_output=True, text=True, shell=False, timeout=60)
        try:
            p = subprocess.run(c["cmd"], cwd=d, capture_output=True, text=True, timeout=c.get("timeout", 120))
        except subprocess.TimeoutExpired:
            return "FAIL", "timeout", ""
        out = (p.stdout + p.stderr)
        ok = (p.returncode == 0) if c["expect"] == "pass" else (p.returncode != 0)
        if ok and c.get("contains") and c["contains"] not in out:
            ok = False
        last = out.strip().splitlines()[-1][:110] if out.strip() else ""
        return ("PASS" if ok else "FAIL"), f"rc={p.returncode} {last}", out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--only", help="comma-separated tool names")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--record", action="store_true", help="write catalog/smoke_results.json (only when nothing failed)")
    a = ap.parse_args()
    cases = load_json(os.path.join(SKILL_DIR, "catalog", "smoke.json"), {"cases": []})["cases"]
    if a.only:
        want = set(a.only.split(","))
        cases = [c for c in cases if c["tool"] in want]
    rows, bad = [], 0
    versions = {}
    for c in cases:
        status, detail, out = run_case(c)
        if status != "SKIPPED" and c["tool"] not in versions:
            versions[c["tool"]] = version_of(c["tool"])
        rows.append({"case": c["id"], "tool": c["tool"], "expect": c["expect"], "status": status, "detail": detail, "version": versions.get(c["tool"], "")})
        bad += status == "FAIL"
        if a.verbose and status == "FAIL":
            print(out[-1500:])
    if a.json:
        print(json.dumps(rows, indent=2))
    else:
        for r in rows:
            print(f"{r['status']:7} {r['case']:28} expect={r['expect']:4} {r['detail']}")
        ran = [r for r in rows if r["status"] != "SKIPPED"]
        print(f"{sum(r['status'] == 'PASS' for r in ran)}/{len(ran)} ran and passed; {len(rows) - len(ran)} skipped (tool not installed)")
        for t, v in sorted(versions.items()):
            print(f"  {t}: {v}")
    if a.record and not bad:
        import datetime
        path = os.path.join(SKILL_DIR, "catalog", "smoke_results.json")
        old = load_json(path, {"tools": {}})["tools"]
        for r in rows:
            if r["status"] == "PASS":
                e = old.setdefault(r["tool"], {"cases": 0})
                e["version"], e["verified_at"] = r["version"], datetime.date.today().isoformat()
        for t in old:
            old[t]["cases"] = sum(1 for r in rows if r["tool"] == t and r["status"] == "PASS") or old[t]["cases"]
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"schema": 1, "note": "Tools whose catalog commands and config templates passed scripts/smoke_tools.py (good fixtures pass, bad fixtures fail).", "tools": old}, fh, indent=1, sort_keys=True)
            fh.write("\n")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
