#!/usr/bin/env python3
"""Verify every catalog repository slug exists and is canonical (no redirect), without the GitHub API rate limit.
Exit 1 when a slug is missing (404) or has moved (301/302). Network: github.com only."""
import argparse
import signal
import concurrent.futures as cf
import os
import sys
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import load_json, SKILL_DIR  # noqa: E402

if hasattr(signal, "SIGPIPE"):
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)



class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def check(slug):
    try:
        r = OPENER.open(urllib.request.Request(f"https://github.com/{slug}", method="HEAD", headers={"User-Agent": "engineering-pipeline-slugs"}), timeout=20)
        return slug, r.status, ""
    except urllib.error.HTTPError as e:
        return slug, e.code, (e.headers.get("Location") or "").replace("https://github.com/", "")
    except (urllib.error.URLError, TimeoutError) as e:
        return slug, 0, str(e)[:80]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("slugs", nargs="*", help="OWNER/REPO (default: whole catalog)")
    ap.add_argument("--catalog", default=os.path.join(SKILL_DIR, "catalog", "catalog.json"))
    a = ap.parse_args()
    slugs = a.slugs or [t["repo"] for t in load_json(a.catalog, {"tools": []})["tools"]]
    with cf.ThreadPoolExecutor(12) as ex:
        res = list(ex.map(check, slugs))
    bad = [r for r in res if r[1] != 200]
    print(f"{len(res)} checked, {len(bad)} problem(s)")
    for slug, code, extra in bad:
        kind = "MOVED" if code in (301, 302, 307, 308) else "MISSING" if code == 404 else f"ERROR {code}"
        print(f"{kind:8} {slug}" + (f" -> {extra}" if extra else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
