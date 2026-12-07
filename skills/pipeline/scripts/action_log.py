#!/usr/bin/env python3
"""Append-only agent action log (JSONL) with secret redaction. Tier 5 is human-only."""
import argparse
import signal
import datetime
import json
import os
import re
import sys

LOG = os.path.join(".pipeline", "action-log.jsonl")
REDACT = [
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"(?i)\b(api[_-]?key|secret|token|passw(or)?d)\b\s*[:=]\s*\S+"),
    re.compile(r"(?i)(authorization:\s*bearer\s+)\S+"),
]
TIERS = {0: "observe", 1: "edit", 2: "commit", 3: "publish", 4: "release", 5: "production"}

if hasattr(signal, "SIGPIPE"):
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)



def redact(s):
    s = str(s)
    for rx in REDACT:
        s = rx.sub("[REDACTED]", s)
    return s


def log_event(tier, action, target="", result="ok", actor="agent", note="", path=LOG):
    rec = {"ts": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "tier": tier,
           "tier_name": TIERS.get(tier, "?"), "actor": actor, "action": redact(action)[:300],
           "target": redact(target)[:300], "result": result, "note": redact(note)[:500]}
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def read_log(path=LOG):
    try:
        with open(path, encoding="utf-8") as fh:
            return [json.loads(ln) for ln in fh if ln.strip()]
    except OSError:
        return []


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    lg = sub.add_parser("log")
    lg.add_argument("--tier", type=int, required=True, choices=range(0, 6))
    lg.add_argument("--action", required=True)
    lg.add_argument("--target", default="")
    lg.add_argument("--result", default="ok")
    lg.add_argument("--note", default="")
    lg.add_argument("--human", action="store_true", help="record an action performed by a human")
    lg.add_argument("--file", default=LOG)
    sh = sub.add_parser("show")
    sh.add_argument("--tail", type=int, default=20)
    sh.add_argument("--file", default=LOG)
    sm = sub.add_parser("summary")
    sm.add_argument("--file", default=LOG)
    a = ap.parse_args()
    if a.cmd == "log":
        if a.tier == 5 and not a.human:
            print("Tier 5 (production) is human-only; an agent must stop and hand off.", file=sys.stderr)
            return 2
        print(json.dumps(log_event(a.tier, a.action, a.target, a.result, "human" if a.human else "agent", a.note, a.file)))
        return 0
    recs = read_log(a.file)
    if a.cmd == "show":
        for r in recs[-a.tail:]:
            print(f"{r['ts']} T{r['tier']} {r['actor']:5} {r['result']:7} {r['action']} {r['target']}")
        return 0
    counts = {}
    for r in recs:
        counts[r["tier"]] = counts.get(r["tier"], 0) + 1
    print(json.dumps({"total": len(recs), "by_tier": {f"T{k}": v for k, v in sorted(counts.items())}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
