#!/usr/bin/env python3
"""Detect repository archetype(s) from manifests. Read-only."""
import argparse
import json
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import walk, read, rel  # noqa: E402

WEB_JS = {"next", "astro", "express", "fastify", "hono", "@nestjs/core", "vite", "koa", "remix", "@remix-run/node", "nuxt", "@sveltejs/kit"}
MOBILE_JS = {"react-native", "expo", "electron", "@capacitor/core", "@tauri-apps/api", "@tauri-apps/cli"}
AI_JS = {"ai", "openai", "@anthropic-ai/sdk", "langchain", "@langchain/core", "@modelcontextprotocol/sdk", "@anthropic-ai/claude-agent-sdk", "litellm"}
DOCS_JS = {"@astrojs/starlight", "docusaurus", "@docusaurus/core", "vitepress", "nextra"}
WEB_PY = ("fastapi", "django", "flask", "starlette", "litestar", "aiohttp")
ML_PY = ("torch", "tensorflow", "scikit-learn", "polars", "dvc", "mlflow", "dagster", "apache-airflow", "dbt-core", "great-expectations", "keras", "xgboost")
AI_PY = ("anthropic", "openai", "langchain", "langgraph", "mcp", "litellm", "claude-agent-sdk", "crewai", "llama-index")
WEB_GO = ("gin-gonic/gin", "labstack/echo", "gofiber/fiber", "go-chi/chi", "gorilla/mux")
WEB_RS = ("axum", "actix-web", "rocket", "warp", "poem")
EMB_RS = ("embassy", "cortex-m", "esp-hal", "rtic")
FILE_SIGNALS = {
    "systems-embedded": {"platformio.ini", "west.yml", "prj.conf", "sdkconfig.defaults"},
    "data-ml": {"dbt_project.yml", "dvc.yaml", "MLproject", "workspace.yaml"},
    "infrastructure": {"Pulumi.yaml", "Chart.yaml", "kustomization.yaml"},
    "smart-contract": {"foundry.toml", "truffle-config.js"},
    "monorepo": {"pnpm-workspace.yaml", "turbo.json", "nx.json", "lerna.json", "go.work"},
    "ai-agent": {"SKILL.md", ".mcp.json", "mcp.json"},
    "docs": {"mkdocs.yml", "book.toml", "docusaurus.config.js", "docusaurus.config.ts", "conf.py"},
}
PRIORITY = ["web-api", "mobile-desktop", "systems-embedded", "smart-contract", "infrastructure", "data-ml", "cli", "library", "docs", "ai-agent", "monorepo"]
EXT_SIGNALS = {".tf": "infrastructure", ".sol": "smart-contract", ".ld": "systems-embedded", ".tfvars": "infrastructure"}


def detect(root):
    sig = defaultdict(list)

    def add(arch, why):
        if why not in sig[arch]:
            sig[arch].append(why)

    for path in walk(root, max_depth=5):
        r = rel(path, root)
        b = os.path.basename(path)
        ext = os.path.splitext(b)[1].lower()
        for arch, names in FILE_SIGNALS.items():
            if b in names:
                add(arch, r)
        if ext in EXT_SIGNALS:
            add(EXT_SIGNALS[ext], r)
        if b.startswith("hardhat.config."):
            add("smart-contract", r)
        if b == "plugin.json" and ".claude-plugin" in r:
            add("ai-agent", r)
        if b == "project.pbxproj":
            add("mobile-desktop", r)
        if b == "package.json":
            try:
                pkg = json.loads(read(path))
            except ValueError:
                continue
            deps = set()
            for k in ("dependencies", "devDependencies", "peerDependencies"):
                deps |= set((pkg.get(k) or {}).keys())
            for hit in sorted(deps & WEB_JS):
                add("web-api", f"{r}: {hit}")
            for hit in sorted(deps & MOBILE_JS):
                add("mobile-desktop", f"{r}: {hit}")
            for hit in sorted(deps & AI_JS):
                add("ai-agent", f"{r}: {hit}")
            for hit in sorted(deps & DOCS_JS):
                add("docs", f"{r}: {hit}")
            if "hardhat" in deps:
                add("smart-contract", f"{r}: hardhat")
            if pkg.get("bin"):
                add("cli", f"{r}: bin")
            if pkg.get("workspaces"):
                add("monorepo", f"{r}: workspaces")
            if not pkg.get("private") and any(pkg.get(k) for k in ("exports", "main", "types", "module")) and not (deps & WEB_JS):
                add("library", f"{r}: exports/main/types (public package)")
        elif b in ("pyproject.toml", "setup.py", "setup.cfg", "Pipfile") or (b.startswith("requirements") and ext == ".txt"):
            t = read(path).lower()
            for pat, arch in ((WEB_PY, "web-api"), (ML_PY, "data-ml"), (AI_PY, "ai-agent")):
                for hit in pat:
                    if re.search(r"(^|[\"'\s,\[])" + re.escape(hit) + r"([\"'\s>=<~!\[,]|$)", t, re.M):
                        add(arch, f"{r}: {hit}")
            if "[project.scripts]" in t or "console_scripts" in t:
                add("cli", f"{r}: scripts entry points")
            if "[build-system]" in t and "[project.scripts]" not in t:
                add("library", f"{r}: [build-system] without scripts")
        elif b == "Cargo.toml":
            t = read(path)
            if "[workspace]" in t:
                add("monorepo", f"{r}: [workspace]")
            if "[[bin]]" in t:
                add("cli", f"{r}: [[bin]]")
            if re.search(r"^\[lib\]", t, re.M):
                add("library", f"{r}: [lib]")
            for hit in WEB_RS:
                if re.search(r"^\s*" + hit + r"\s*=", t, re.M):
                    add("web-api", f"{r}: {hit}")
            for hit in EMB_RS:
                if re.search(r"^\s*" + hit + r"[\w-]*\s*=", t, re.M):
                    add("systems-embedded", f"{r}: {hit}")
        elif b == "go.mod":
            t = read(path)
            for hit in WEB_GO:
                if hit in t:
                    add("web-api", f"{r}: {hit}")
        elif b == "main.go" and "/cmd/" in "/" + r:
            add("cli", r)
        elif b in ("pom.xml", "build.gradle", "build.gradle.kts"):
            t = read(path)
            if "spring-boot" in t:
                add("web-api", f"{r}: spring-boot")
            if "com.android.application" in t:
                add("mobile-desktop", f"{r}: com.android.application")
        elif b == "pubspec.yaml" and "flutter" in read(path):
            add("mobile-desktop", f"{r}: flutter")
        elif b == "CMakeLists.txt" and "arm-none-eabi" in read(path):
            add("systems-embedded", f"{r}: arm-none-eabi")
        elif b == "app.json" and '"expo"' in read(path):
            add("mobile-desktop", f"{r}: expo")
        if b.endswith(".py") and "/dags/" in "/" + r:
            add("data-ml", f"{r}: airflow dags/")
    ranked = sorted(sig.items(), key=lambda kv: (-len(kv[1]), PRIORITY.index(kv[0]) if kv[0] in PRIORITY else 99))
    archetypes = [{"name": k, "score": len(v), "signals": v[:8]} for k, v in ranked]
    names = [a["name"] for a in archetypes]
    primary = next((n for n in names if n != "monorepo"), names[0] if names else "unknown")
    return {"root": os.path.abspath(root), "primary": primary, "composite": "monorepo" in names and len(names) > 1,
            "archetypes": archetypes}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("path", nargs="?", default=".")
    ap.add_argument("--format", choices=("text", "json"), default="text")
    a = ap.parse_args()
    res = detect(a.path)
    if a.format == "json":
        print(json.dumps(res, indent=2))
        return 0
    print(f"primary: {res['primary']}" + ("  (composite monorepo: strictest profile wins per package)" if res["composite"] else ""))
    for arch in res["archetypes"]:
        print(f"- {arch['name']} (score {arch['score']})")
        for s in arch["signals"]:
            print(f"    {s}")
    if not res["archetypes"]:
        print("no archetype signals found; ask the user what this project is")
    return 0


if __name__ == "__main__":
    sys.exit(main())
