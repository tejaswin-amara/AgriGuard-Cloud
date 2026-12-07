#!/usr/bin/env python3
# pipeline-safety: allow-examples
"""Check GitHub Actions workflows and Dockerfiles for mutable references and risky patterns."""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import walk, read, finding, report, rel  # noqa: E402

SHA = re.compile(r"^[0-9a-f]{40}$")
USES = re.compile(r"^\s*-?\s*uses:\s*['\"]?([^\s'\"#]+)", re.M)
INJECT = re.compile(r"\$\{\{\s*github\.(event\.(issue|pull_request|comment|review|review_comment|head_commit|commits|discussion)[\w.\[\]*]*\.(title|body|message|name|label|email)|head_ref)\s*\}\}")


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def check_workflow(path, root):
    t = read(path)
    name = rel(path, root)
    out = []
    for m in USES.finditer(t):
        ref = m.group(1)
        ln = line_of(t, m.start())
        if ref.startswith("./"):
            continue
        if ref.startswith("docker://"):
            if "@sha256:" not in ref:
                out.append(finding("P001", "high", name, ln, f"container action {ref} not pinned by digest", "Pin docker://image@sha256:<digest>"))
            continue
        if "@" not in ref:
            out.append(finding("P001", "high", name, ln, f"{ref} has no ref", "Pin to a 40-char commit SHA"))
            continue
        repo, version = ref.rsplit("@", 1)
        if not SHA.match(version):
            owner_repo = "/".join(repo.split("/")[:2])
            out.append(finding("P001", "high", name, ln, f"{ref} uses a mutable ref",
                               f"git ls-remote --tags https://github.com/{owner_repo} '{version}' '{version}^{{}}'  (use the ^{{}} SHA if shown), then: uses: {repo}@<sha> # {version}"))
    if not re.search(r"^permissions:", t, re.M):
        out.append(finding("P002", "high", name, None, "no top-level permissions block (token defaults may be broad)", "permissions: contents: read  (widen per job with a reason)"))
    for m in re.finditer(r"permissions:\s*write-all", t):
        out.append(finding("P003", "critical", name, line_of(t, m.start()), "permissions: write-all", "Grant only the scopes each job needs"))
    if "pull_request_target" in t and re.search(r"github\.event\.pull_request\.head\.(sha|ref)|github\.head_ref", t):
        out.append(finding("P004", "critical", name, None, "pull_request_target combined with checkout of PR head code", "Use pull_request, or never run untrusted code with secrets/write token"))
    for m in re.finditer(r"ACTIONS_ALLOW_UNSECURE_NODE_VERSION", t):
        out.append(finding("P005", "high", name, line_of(t, m.start()), "unsecure Node version override", "Remove; upgrade the action"))
    for m in re.finditer(r"(curl|wget)[^\n|]*\|\s*(sudo\s+)?(ba)?sh\b", t):
        out.append(finding("P006", "high", name, line_of(t, m.start()), "pipe-to-shell install", "Download, verify checksum/signature, then run"))
    for m in INJECT.finditer(t):
        out.append(finding("P007", "high", name, line_of(t, m.start()), "untrusted event field interpolated in workflow expression (script injection risk)", "Pass via env: and reference the env var in the shell"))
    if re.search(r"actions/checkout@", t) and "persist-credentials" not in t:
        out.append(finding("P010", "medium", name, None, "checkout keeps the token in .git/config", "with: persist-credentials: false"))
    if "harden-runner" not in t:
        out.append(finding("P009", "low", name, None, "no harden-runner step (egress filtering)", "First step: step-security/harden-runner pinned by SHA, egress-policy: audit then block"))
    return out


def check_dockerfile(path, root):
    out = []
    name = rel(path, root)
    for i, ln in enumerate(read(path).splitlines(), 1):
        m = re.match(r"\s*FROM\s+(--platform=\S+\s+)?(\S+)", ln, re.I)
        if not m or m.group(2).lower() == "scratch" or m.group(2).startswith("$"):
            continue
        img = m.group(2)
        if "@sha256:" in img:
            continue
        if img.endswith(":latest") or ":" not in img:
            out.append(finding("P008", "high", name, i, f"{img} floats on latest", "Pin tag and digest: image:tag@sha256:<digest>"))
        else:
            out.append(finding("P008", "medium", name, i, f"{img} not pinned by digest", "Add @sha256:<digest> (crane digest / docker buildx imagetools inspect)"))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("path", nargs="?", default=".")
    ap.add_argument("--format", choices=("text", "json"), default="text")
    ap.add_argument("--fail-on", default="high", choices=("low", "medium", "high", "critical"))
    a = ap.parse_args()
    found, n = [], 0
    for f in walk(a.path, max_depth=8):
        norm = f.replace(os.sep, "/")
        if "/.github/workflows/" in norm and norm.endswith((".yml", ".yaml")):
            found += check_workflow(f, a.path)
            n += 1
        elif os.path.basename(f).startswith("Dockerfile") or f.endswith(".dockerfile"):
            found += check_dockerfile(f, a.path)
            n += 1
    return report(found, a.format, f"pin/permission check ({n} file(s))", a.fail_on)


if __name__ == "__main__":
    sys.exit(main())
