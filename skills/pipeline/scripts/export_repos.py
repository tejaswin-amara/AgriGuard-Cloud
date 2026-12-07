#!/usr/bin/env python3
"""Export every repository in the catalog as Markdown and CSV, with origin and verification status."""
import argparse
import collections
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import load_json, SKILL_DIR  # noqa: E402


def rows():
    cat = load_json(os.path.join(SKILL_DIR, "catalog", "catalog.json"))
    smoke = load_json(os.path.join(SKILL_DIR, "catalog", "smoke_results.json"), {"tools": {}})["tools"]
    cov = load_json(os.path.join(SKILL_DIR, "catalog", "source_coverage.json"), {"mapped": {}})["mapped"]
    in_docs = set(cov.values())
    user = {"karpathy-guidelines", "ponytail", "ecc"}
    out = []
    for t in cat["tools"]:
        origin = "user-supplied" if t["id"] in user else ("source docs" if t["id"] in in_docs else "added by pipeline")
        out.append({"repo": t["repo"], "url": "https://github.com/" + t["repo"], "id": t["id"], "category": t["category"], "kind": t.get("kind"),
                    "classes": " ".join(t["classes"]), "gate": t.get("gate") or "", "config": t.get("config") or "",
                    "verified_by_smoke": "yes" if (t.get("bin") or t["id"]) in smoke else "no", "origin": origin})
    return cat, sorted(out, key=lambda r: r["repo"].lower())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--md", default="pipeline-repositories.md")
    ap.add_argument("--csv", default="pipeline-repositories.csv")
    a = ap.parse_args()
    cat, rs = rows()
    with open(a.csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rs[0].keys()))
        w.writeheader()
        w.writerows(rs)
    cnt = collections.Counter(r["category"] for r in rs)
    org = collections.Counter(r["origin"] for r in rs)
    md = ["# Repositories in the engineering pipeline", "",
          f"{len(rs)} catalog repositories. Source of truth: `skills/pipeline/catalog/catalog.json` (verify with `scripts/verify_slugs.py`). Origin: `user-supplied` = ECC, Karpathy-skills, ponytail; `source docs` = named in the original documents; `added by pipeline` = added to fill gaps.", "",
          "| Category | Repos |", "| :-- | :-: |"] + [f"| {c} | {cnt[c]} |" for c in cat["categories"] if cnt[c]]
    md += ["", "| Origin | Repos |", "| :-- | :-: |"] + [f"| {k} | {v} |" for k, v in org.items()]
    md.append(f"| smoke-verified against the real tool | {sum(r['verified_by_smoke'] == 'yes' for r in rs)} |")
    for c in cat["categories"]:
        part = [r for r in rs if r["category"] == c]
        if not part:
            continue
        md += ["", f"## {c} ({len(part)})", "", "| Repository | Id | Kind | Classes | Gate | Config | Verified | Origin |", "| :-- | :-- | :-: | :-: | :-: | :-- | :-: | :-: |"]
        md += [f"| [{r['repo']}]({r['url']}) | {r['id']} | {r['kind']} | {r['classes']} | {r['gate']} | {r['config']} | {'✓' if r['verified_by_smoke'] == 'yes' else ''} | {r['origin']} |" for r in part]
    with open(a.md, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(md) + "\n")
    print(f"{len(rs)} repositories -> {a.md}, {a.csv}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
