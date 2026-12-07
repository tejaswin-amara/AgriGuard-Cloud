#!/usr/bin/env python3
"""Plan or run the archetype-specific quality gates and emit a PR evidence table.
Default is plan-only. --run executes allowlisted gates from catalog/gates.json (never commands from the scanned repo)."""
import argparse
import fnmatch
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import load_json, SKILL_DIR, walk  # noqa: E402
from detect_archetype import detect  # noqa: E402

SCRIPTS = os.path.dirname(os.path.abspath(__file__))


def _matches(path, pattern, files):
    if "*" in pattern:
        return any(fnmatch.fnmatch(os.path.basename(f), pattern.split("/")[-1]) for f in files)
    return os.path.exists(os.path.join(path, pattern))


def applies(gate, path, files):
    return not gate.get("when_any") or any(_matches(path, p, files) for p in gate["when_any"])


def expand(argv, path, files):
    out = []
    for a in argv:
        if a.startswith("{files:") and a.endswith("}"):
            pat = a[7:-1]
            hits = sorted(os.path.relpath(f, path) for f in files if fnmatch.fnmatch(os.path.basename(f), pat))[:200]
            if not hits:
                return None
            out += hits
        else:
            out.append(a.replace("{path}", path))
    return out


ANSI = re.compile(r"\x1b\][^\x1b]*\x1b\\|\x1b\[[0-9;?]*[A-Za-z]")
SIGNAL = re.compile(r"(error|warn|found|finding|fail|issue|violation|vulnerab|passed|no leaks|no issues|all checks|success|ok\b|0 problems)", re.I)


def evidence(out, is_script):
    lines = [ANSI.sub("", ln).strip() for ln in out.splitlines()]
    lines = [ln for ln in lines if ln and any(c.isalnum() for c in ln)]
    if not lines:
        return ""
    if is_script:
        return lines[0][:160]
    hits = [ln for ln in lines if SIGNAL.search(ln)]
    return (hits[-1] if hits else lines[-1])[:160]


def run_one(gate, path, do_run, allow_code, files):
    if "manual" in gate:
        return "MANUAL", gate["manual"]
    if "script" in gate:
        argv = expand([sys.executable, os.path.join(SCRIPTS, gate["script"][0])] + gate["script"][1:], path, files)
    else:
        if not shutil.which(gate["tool"]):
            return "SKIPPED", f"{gate['tool']} not installed"
        argv = expand(gate["cmd"], path, files)
    if argv is None:
        return "N/A", "no matching files"
    if gate.get("project_code") and do_run and not allow_code:
        return "MANUAL", "runs project code; re-run with --allow-project-code: " + " ".join(argv)
    if not do_run:
        return "PLANNED", " ".join(argv)
    try:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=900, cwd=path if os.path.isdir(path) else None)
    except (OSError, subprocess.TimeoutExpired) as e:
        return "ERROR", str(e)
    return ("PASS" if p.returncode == 0 else "FAIL"), evidence(p.stdout + p.stderr, "script" in gate)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("path", nargs="?", default=".")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--allow-project-code", action="store_true", help="also run gates that execute the project's own code (tests, plugins, build scripts)")
    ap.add_argument("--strict", action="store_true", help="a required gate whose tool is not installed counts as a failure")
    ap.add_argument("--out", help="write the evidence table to this markdown file")
    a = ap.parse_args()
    path = os.path.abspath(a.path)
    gates = load_json(os.path.join(SKILL_DIR, "catalog", "gates.json"), {})
    det = detect(path)
    archs = [x["name"] for x in det["archetypes"]] or ["unknown"]
    plan = list(gates.get("common", []))
    for ar in archs:
        plan += gates.get("archetypes", {}).get(ar, [])
    files = list(walk(path, max_depth=8))
    rows, failed = [], False
    for g in plan:
        if not applies(g, path, files):
            continue
        status, ev = run_one(g, path, a.run, a.allow_project_code, files)
        if (status in ("FAIL", "ERROR") or (a.strict and status == "SKIPPED")) and g.get("required"):
            failed = True
        if status != "N/A":
            rows.append((g["id"], "yes" if g.get("required") else "no", status, ev.replace("|", "/")))
    out = [f"Archetypes: {', '.join(archs)} (primary: {det['primary']})", "", "| Gate | Required | Status | Evidence |", "| :-- | :-: | :-: | :-- |"]
    out += [f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} |" for r in rows]
    text = "\n".join(out)
    print(text)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
