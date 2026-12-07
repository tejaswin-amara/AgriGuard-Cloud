#!/usr/bin/env python3
"""SLO arithmetic: error budget, multi-window multi-burn-rate alert table, burn rate from an observed error rate."""
import argparse
import signal
import json

ALERTS = [("page", 14.4, 1, 5), ("page", 6.0, 6, 30), ("ticket", 3.0, 24, 120), ("ticket", 1.0, 72, 360)]

if hasattr(signal, "SIGPIPE"):
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)



def fmt_minutes(m):
    return f"{m:.2f} min" if m < 120 else f"{m / 60:.2f} h"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--slo", type=float, required=True, help="target percent, e.g. 99.9")
    ap.add_argument("--window-days", type=float, default=30)
    ap.add_argument("--error-rate", type=float, help="observed error ratio (0.002 = 0.2%%) to compute burn rate")
    ap.add_argument("--elapsed-hours", type=float, help="hours spent at that error rate, to compute budget consumed")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    budget = 1 - a.slo / 100.0
    window_h = a.window_days * 24
    out = {"slo_percent": a.slo, "window_days": a.window_days, "error_budget_ratio": budget,
           "full_downtime_minutes": budget * window_h * 60, "alerts": []}
    for sev, burn, long_h, short_min in ALERTS:
        out["alerts"].append({"severity": sev, "burn_rate": burn, "long_window_hours": long_h, "short_window_minutes": short_min,
                              "budget_consumed_when_firing_percent": round(burn * long_h / window_h * 100, 2),
                              "error_ratio_threshold": burn * budget})
    if a.error_rate is not None:
        burn = a.error_rate / budget
        out["observed_burn_rate"] = burn
        if a.elapsed_hours is not None:
            out["budget_consumed_percent"] = round(burn * a.elapsed_hours / window_h * 100, 2)
        out["hours_to_exhaustion"] = None if burn == 0 else window_h / burn
    if a.json:
        print(json.dumps(out, indent=2))
        return 0
    print(f"SLO {a.slo}% over {a.window_days:g} days: error budget {budget * 100:.4g}% = {fmt_minutes(out['full_downtime_minutes'])} of full downtime")
    print(f"{'severity':8} {'burn':>5} {'long':>6} {'short':>7} {'budget at fire':>15} {'error ratio >':>14}")
    for x in out["alerts"]:
        print(f"{x['severity']:8} {x['burn_rate']:>5g} {x['long_window_hours']:>5g}h {x['short_window_minutes']:>6g}m {x['budget_consumed_when_firing_percent']:>14g}% {x['error_ratio_threshold']:>14.5g}")
    if "observed_burn_rate" in out:
        print(f"observed burn rate {out['observed_burn_rate']:.2f}" + (f", budget consumed {out['budget_consumed_percent']}%" if "budget_consumed_percent" in out else "")
              + (f", exhausted in {out['hours_to_exhaustion']:.1f} h" if out["hours_to_exhaustion"] else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
