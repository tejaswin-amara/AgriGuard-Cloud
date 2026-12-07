#!/usr/bin/env python3
"""Compute the five DORA software-delivery metrics from a JSON list of deployments. Directional, never a ranking.
Input item: {"deployed_at": ISO, "first_commit_at": ISO, "failed": bool, "rework": bool, "restored_at": ISO|null}"""
import argparse
import signal
import datetime
import json
import statistics

if hasattr(signal, "SIGPIPE"):
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)



def ts(s):
    return datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))


def hours(a, b):
    return (ts(b) - ts(a)).total_seconds() / 3600


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("file")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    with open(a.file, encoding="utf-8") as fh:
        deps = json.load(fh)
    if not deps:
        print("no deployments")
        return 2
    n = len(deps)
    times = sorted(ts(d["deployed_at"]) for d in deps)
    span_days = max((times[-1] - times[0]).total_seconds() / 86400, 1)
    lead = [hours(d["first_commit_at"], d["deployed_at"]) for d in deps if d.get("first_commit_at")]
    rec = [hours(d["deployed_at"], d["restored_at"]) for d in deps if d.get("failed") and d.get("restored_at")]
    out = {"deployments": n, "period_days": round(span_days, 1),
           "deployment_frequency_per_day": round(n / span_days, 3),
           "change_lead_time_median_hours": round(statistics.median(lead), 2) if lead else None,
           "change_failure_rate": round(sum(bool(d.get("failed")) for d in deps) / n, 4),
           "failed_deployment_recovery_median_hours": round(statistics.median(rec), 2) if rec else None,
           "deployment_rework_rate": round(sum(bool(d.get("rework")) for d in deps) / n, 4),
           "note": "Read as a system: throughput (frequency, lead time, recovery) against instability (failure and rework rate). DORA 2025 dropped elite/high/medium/low tiers."}
    if a.json:
        print(json.dumps(out, indent=2))
    else:
        for k, v in out.items():
            print(f"{k}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
