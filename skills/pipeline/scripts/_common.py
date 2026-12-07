"""Shared helpers. Standard library only; never executes scanned content."""
import json
import os
import signal
import sys

if hasattr(signal, "SIGPIPE"):
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", "target",
             ".next", ".turbo", ".tox", ".mypy_cache", ".pytest_cache", "vendor", ".terraform", ".pipeline"}
SEV = {"info": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def walk(root, max_depth=6, exts=None, names=None):
    root = os.path.abspath(root)
    if os.path.isfile(root):
        yield root
        return
    base = root.rstrip(os.sep).count(os.sep)
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        if dirpath.count(os.sep) - base >= max_depth:
            dirnames[:] = []
        for name in filenames:
            ext = os.path.splitext(name)[1].lower()
            if (not exts and not names) or (exts and ext in exts) or (names and name in names):
                yield os.path.join(dirpath, name)


def read(path, limit=2_000_000):
    try:
        with open(path, "rb") as fh:
            return fh.read(limit).decode("utf-8", "replace")
    except OSError:
        return ""


def load_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def finding(rule, severity, file, line, message, fix=""):
    return {"rule": rule, "severity": severity, "file": file, "line": line, "message": message, "fix": fix}


def report(findings, fmt="text", title="report", fail_on="high", extra=None):
    findings = sorted(findings, key=lambda f: (-SEV[f["severity"]], f["file"], f["line"] or 0))
    failing = [f for f in findings if SEV[f["severity"]] >= SEV[fail_on]]
    if fmt == "json":
        out = {"title": title, "count": len(findings), "failing": len(failing), "findings": findings}
        if extra:
            out.update(extra)
        print(json.dumps(out, indent=2))
    else:
        print(f"# {title}: {len(findings)} finding(s), {len(failing)} at or above '{fail_on}'")
        for f in findings:
            loc = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
            print(f"[{f['severity'].upper():8}] {f['rule']} {loc} - {f['message']}")
            if f["fix"]:
                print(f"           fix: {f['fix']}")
    return 1 if failing else 0


def rel(path, root):
    base = root if os.path.isdir(root) else os.path.dirname(os.path.abspath(root))
    return os.path.relpath(path, base).replace(os.sep, "/")


def die(msg, code=2):
    print(msg, file=sys.stderr)
    sys.exit(code)
