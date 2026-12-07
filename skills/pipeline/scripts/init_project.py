#!/usr/bin/env python3
"""Bootstrap a project with the standard: AGENTS.md, first ADR, PR template, Renovate, lefthook, mise and the
archetype's config templates. Never overwrites existing files. Dry run by default; --write applies."""
import argparse
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import SKILL_DIR  # noqa: E402
from detect_archetype import detect  # noqa: E402

T = os.path.join(SKILL_DIR, "templates")
TT = os.path.join(T, "tools")
BASE = [
    ("AGENTS.template.md", T, "AGENTS.md"),
    ("PR_EVIDENCE.md", T, ".github/pull_request_template.md"),
    ("renovate.json", T, "renovate.json"),
    ("lefthook.yml", T, "lefthook.yml"),
    ("mise.toml", T, "mise.toml"),
    (".gitleaks.toml", TT, ".gitleaks.toml"),
    ("_typos.toml", TT, "_typos.toml"),
]
BY_MANIFEST = {
    "pyproject.toml": [("ruff.toml", "ruff.toml"), ("mypy.ini", "mypy.ini"), ("pytest.ini", "pytest.ini")],
    "package.json": [("biome.json", "biome.json"), ("vitest.config.ts", "vitest.config.ts"), ("knip.json", "knip.json")],
    "go.mod": [(".golangci.yml", ".golangci.yml")],
    "Cargo.toml": [("deny.toml", "deny.toml")],
}
BY_ARCH = {
    "infrastructure": [(".tflint.hcl", ".tflint.hcl"), (".checkov.yaml", ".checkov.yaml"), (".hadolint.yaml", ".hadolint.yaml")],
    "smart-contract": [("foundry.toml", "foundry.toml"), ("slither.config.json", "slither.config.json")],
    "systems-embedded": [(".clang-format", ".clang-format"), ("project.yml", "project.yml")],
    "docs": [(".markdownlint-cli2.jsonc", ".markdownlint-cli2.jsonc"), ("lychee.toml", "lychee.toml"), (".vale.ini", ".vale.ini")],
    "web-api": [("openapi.yaml", "openapi.yaml")],
    "data-ml": [(".sqlfluff", ".sqlfluff")],
}
ADR = """# ADR-0001: Record architecture decisions

- **Status:** Accepted
- **Date:** {date}

## Context

We need a durable record of significant decisions (stack, architecture, dependencies) that humans and AI agents can read.

## Decision

Use Architecture Decision Records in `docs/architecture/adr/`, one file per decision, starting from `ADR_TEMPLATE.md` of the pipeline skill. Core-stack changes require an ADR that is accepted before implementation.

## Consequences

Decisions become reviewable and reversible. Agents treat accepted ADRs as higher authority than incidental code patterns.
"""


def plan(project):
    det = detect(project)
    files = [(n, d, dst) for n, d, dst in BASE]
    for manifest, items in BY_MANIFEST.items():
        if os.path.exists(os.path.join(project, manifest)):
            files += [(n, TT, dst) for n, dst in items]
    for arch in [a["name"] for a in det["archetypes"]]:
        files += [(n, TT, dst) for n, dst in BY_ARCH.get(arch, [])]
    seen, uniq = set(), []
    for item in files:
        if item[2] not in seen:
            seen.add(item[2])
            uniq.append(item)
    return det, uniq


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("project", nargs="?", default=".")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    det, files = plan(a.project)
    archs = ", ".join(x["name"] for x in det["archetypes"]) or "unknown"
    print(f"archetypes: {archs}")
    wrote = 0
    for name, src_dir, dst in files:
        target = os.path.join(a.project, dst)
        src = os.path.join(src_dir, name)
        if os.path.exists(target):
            print(f"SKIP   {dst} (exists)")
            continue
        print(f"{'CREATE' if a.write else 'WOULD CREATE'} {dst}")
        if a.write:
            os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
            if name == "AGENTS.template.md":
                text = open(src, encoding="utf-8").read().replace("<name>", os.path.basename(os.path.abspath(a.project))).replace("<web-api | cli | ...>", det["primary"])
                with open(target, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(text)
            else:
                shutil.copy(src, target)
            wrote += 1
    adr = os.path.join(a.project, "docs", "architecture", "adr", "0001-record-architecture-decisions.md")
    if not os.path.exists(adr):
        print(f"{'CREATE' if a.write else 'WOULD CREATE'} docs/architecture/adr/0001-record-architecture-decisions.md")
        if a.write:
            import datetime
            os.makedirs(os.path.dirname(adr), exist_ok=True)
            with open(adr, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(ADR.format(date=datetime.date.today().isoformat()))
            wrote += 1
    gi = os.path.join(a.project, ".gitignore")
    cur = open(gi, encoding="utf-8").read() if os.path.exists(gi) else ""
    if ".pipeline/" not in cur:
        print(f"{'APPEND' if a.write else 'WOULD APPEND'} .gitignore: .pipeline/")
        if a.write:
            with open(gi, "a", encoding="utf-8", newline="\n") as fh:
                fh.write(("\n" if cur and not cur.endswith("\n") else "") + ".pipeline/\n")
    print(("wrote %d file(s)" % wrote) if a.write else "dry run; add --write to apply. Next: pipeline.py pin --write, hooks --write, doctor, gate")
    return 0


if __name__ == "__main__":
    sys.exit(main())
