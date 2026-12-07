#!/usr/bin/env python3
"""Adoption gate for GitHub-hosted tools/dependencies: archived, maintenance, license (policy), provenance hints, Scorecard.
Network: api.github.com (set GITHUB_TOKEN to avoid rate limits) and api.securityscorecards.dev. Use --offline to skip."""
import argparse
import datetime
import json
import os
import sys
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import load_json, SKILL_DIR  # noqa: E402

POLICY = os.path.join(SKILL_DIR, "templates", "license-policy.json")
SIG_HINTS = (".sig", ".sigstore", ".sigstore.json", ".intoto.jsonl", ".att", ".pem", "checksums.txt", "SHA256SUMS", ".asc", "attestation")


def http_json(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "engineering-pipeline-adopt"})
    tok = os.environ.get("GITHUB_TOKEN")
    if tok and "github.com" in url:
        req.add_header("Authorization", f"Bearer {tok}")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.load(r), None
    except urllib.error.HTTPError as e:
        return None, f"HTTP {e.code}" + (" (rate limited: set GITHUB_TOKEN)" if e.code in (403, 429) else "")
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        return None, str(e)


def license_tier(spdx, mode, policy):
    if not spdx or spdx in ("NOASSERTION", "NONE"):
        return "REVIEW", "license not machine-detectable; read the LICENSE file"
    entry = policy["licenses"].get(spdx)
    if not entry:
        return "REVIEW", f"{spdx} not in policy"
    return entry.get(mode, "REVIEW"), entry.get("note", "")


def check(repo, mode="hosted", security_tool=False, offline=False):
    policy = load_json(POLICY, {"licenses": {}})
    res = {"repo": repo, "checks": [], "verdict": "PASS"}

    def add(name, status, detail):
        res["checks"].append({"check": name, "status": status, "detail": detail})
        if status == "FAIL":
            res["verdict"] = "FAIL"
        elif status == "REVIEW" and res["verdict"] == "PASS":
            res["verdict"] = "REVIEW"

    if offline:
        add("network", "REVIEW", "offline: nothing verified")
        return res
    meta, err = http_json(f"https://api.github.com/repos/{repo}")
    if not meta:
        if err and ("403" in err or "429" in err):
            add("exists", "REVIEW", f"GitHub API unavailable: {err}")
        else:
            add("exists", "FAIL", f"cannot read repository ({err}); slug may be wrong or moved")
        return res
    if meta.get("full_name", "").lower() != repo.lower():
        add("slug", "REVIEW", f"repository moved or renamed: canonical slug is {meta.get('full_name')}")
    add("archived", "FAIL" if meta.get("archived") else "PASS", "archived" if meta.get("archived") else "active")
    pushed = datetime.datetime.fromisoformat(meta["pushed_at"].replace("Z", "+00:00"))
    months = (datetime.datetime.now(datetime.timezone.utc) - pushed).days / 30.4
    limit = 6 if security_tool else 12
    add("maintenance", "PASS" if months <= limit else "FAIL", f"last push {months:.1f} months ago (limit {limit})")
    spdx = (meta.get("license") or {}).get("spdx_id")
    tier, note = license_tier(spdx, mode, policy)
    add("license", "PASS" if tier == "ALLOW" else "FAIL" if tier == "DENY" else "REVIEW", f"{spdx} -> {tier} in mode '{mode}'" + (f" ({note})" if note else ""))
    rel_, _ = http_json(f"https://api.github.com/repos/{repo}/releases/latest")
    if rel_:
        names = [x.get("name", "") for x in rel_.get("assets", [])]
        signed = [n for n in names if n.endswith(SIG_HINTS) or any(h in n for h in SIG_HINTS)]
        add("provenance", "PASS" if signed else "REVIEW", f"release {rel_.get('tag_name')}: " + (f"signature/attestation-like assets: {signed[:3]}" if signed else "no signature assets; verify with gh attestation verify / cosign if published"))
    else:
        add("provenance", "REVIEW", "no GitHub release found; pin a full commit SHA and review the source")
    sc, _ = http_json(f"https://api.securityscorecards.dev/projects/github.com/{repo}")
    if sc and "score" in sc:
        add("scorecard", "PASS" if sc["score"] >= 7 else "REVIEW", f"OpenSSF Scorecard {sc['score']}")
    else:
        add("scorecard", "REVIEW", "no Scorecard result available (run: scorecard --repo=github.com/" + repo + ")")
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("repos", nargs="*", help="OWNER/REPO")
    ap.add_argument("--file", help="text file with one OWNER/REPO per line")
    ap.add_argument("--catalog", help="catalog.json: check every repo entry; with --update write results back")
    ap.add_argument("--update", action="store_true")
    ap.add_argument("--mode", default="dev-tool", choices=("hosted", "hosted-modified", "distributed", "dev-tool"))
    ap.add_argument("--security-tool", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    repos = list(a.repos)
    cat = None
    if a.file:
        repos += [ln.strip() for ln in open(a.file, encoding="utf-8") if ln.strip() and not ln.startswith("#")]
    if a.catalog:
        cat = load_json(a.catalog, {})
        repos += [t["repo"] for t in cat.get("tools", []) if t.get("repo")]
    results = [check(r, a.mode, a.security_tool, a.offline) for r in dict.fromkeys(repos)]
    if cat is not None and a.update and not a.offline:
        now = datetime.date.today().isoformat()
        by = {r["repo"]: r for r in results}
        for t in cat["tools"]:
            r = by.get(t.get("repo"))
            if r:
                t["verified_at"] = now
                t["gate_verdict"] = r["verdict"]
                lic = next((c["detail"].split(" -> ")[0] for c in r["checks"] if c["check"] == "license"), None)
                if lic:
                    t["license"] = lic
        with open(a.catalog, "w", encoding="utf-8") as fh:
            json.dump(cat, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
    if a.json:
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            print(f"{r['verdict']:6} {r['repo']}")
            for c in r["checks"]:
                if c["status"] != "PASS":
                    print(f"         {c['status']:6} {c['check']}: {c['detail']}")
    return 1 if any(r["verdict"] == "FAIL" for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
