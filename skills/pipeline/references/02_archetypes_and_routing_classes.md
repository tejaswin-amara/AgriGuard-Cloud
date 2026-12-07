# Archetypes and the 24 Problem Classes

## 1. Eleven archetypes

`scripts/detect_archetype.py` scores each archetype from manifest and file signals (read-only). A repository can match several; `monorepo` makes the profile composite (see 08).

| Archetype | Primary signals | Gate profile |
| :-- | :-- | :-- |
| `web-api` | `package.json` with Next, Astro, Express, Fastify, Hono, Nest, Vite, Remix, SvelteKit; FastAPI, Django, Flask, Starlette; Spring Boot, Gin, Echo, Chi, Axum, Actix | 08 §web-api |
| `systems-embedded` | `platformio.ini`, `west.yml`, `prj.conf`, `sdkconfig.defaults`, linker scripts `*.ld`, `arm-none-eabi`, Embassy/cortex-m crates | 08 §systems-embedded |
| `cli` | `bin` in `package.json`; `[project.scripts]`; `cmd/` with `main.go`; `[[bin]]` in `Cargo.toml` | 08 §cli |
| `library` | public `package.json` with `exports`/`main`/`types`; `[build-system]` without scripts; `[lib]` in `Cargo.toml` | 08 §library |
| `data-ml` | `dbt_project.yml`, `dvc.yaml`, `MLproject`, Dagster `workspace.yaml`, Airflow `dags/`, PyTorch, TensorFlow, scikit-learn, Polars | 08 §data-ml |
| `infrastructure` | `*.tf`, `Pulumi.yaml`, `Chart.yaml`, `kustomization.yaml` | 08 §infrastructure |
| `mobile-desktop` | React Native, Expo, Electron, Capacitor, Tauri, Flutter, Android `com.android.application`, `*.xcodeproj` | 08 §mobile-desktop |
| `smart-contract` | `foundry.toml`, `hardhat.config.*`, `truffle-config.js`, `*.sol` | 08 §smart-contract |
| `ai-agent` (new) | `SKILL.md`, `.mcp.json`, `.claude-plugin/plugin.json`, Anthropic/OpenAI/LangChain/MCP SDKs | 08 §ai-agent |
| `docs` (new) | `mkdocs.yml`, Docusaurus, Starlight, VitePress, `book.toml`, Sphinx `conf.py` | 08 §docs |
| `monorepo` | `pnpm-workspace.yaml`, `turbo.json`, `nx.json`, `lerna.json`, `go.work`, Cargo `[workspace]`, npm `workspaces` | 08 §monorepo |

## 2. Problem classes

IDs are now `C01` to `C24`; the **Legacy** column is the old `3.x` number. `scripts/pipeline.py route "<task>"` maps free text to classes using `catalog/classes.json`. The table is generated: edit the JSON, then run `scripts/build_docs.py`.

<!-- BEGIN:classes -->
| Class | Legacy | Problem | Gate / tooling | Read |
| :-: | :-: | :-- | :-- | :-: |
| **C01** | 3.1 | Start, scope, choose stack | detect_archetype.py + adoption gate | 03 |
| **C02** | 3.2 | Architecture and stack decision | skills/adr-writer + ADR_TEMPLATE.md + trade-off matrix | 01, 03 |
| **C03** | 3.3 | Debug failure or flaky test | failing reproduction first, then root cause | 01 |
| **C04** | 3.4 | CI/CD and release automation | check_pins.py + actionlint + zizmor | 06 |
| **C05** | 3.5 | Security review and threat modeling | STRIDE_TEMPLATE.md + gitleaks + osv-scanner | 04, 06 |
| **C06** | 3.6 | Dependency and plugin vetting | check_dependency.py (adoption gate) | 06 |
| **C07** | 3.7 | License and compliance triage | license-policy.json + SBOM | 06 |
| **C08** | 3.8 | Database schema change and migration | lint_migration.py | 04 |
| **C09** | 3.9 | API design, versioning, contracts | spectral + oasdiff + buf | 03 |
| **C10** | 3.10 | Web service, jobs, auth, realtime | timeouts, rate limits, idempotency, OpenTelemetry | 03, 04 |
| **C11** | 3.11 | Web interface and state | Lighthouse + Playwright + axe + knip | 03 |
| **C12** | 3.12 | Animation, scroll, 3D | scan_motion.py | 06 |
| **C13** | 3.13 | Accessibility audit (WCAG 2.2) | axe-core + criterion citations | 03 |
| **C14** | 3.14 | Mobile and desktop apps | maestro flows + CI-isolated signing | 08 |
| **C15** | 3.15 | Firmware, RTOS, embedded | host HAL tests + cppcheck + size budget | 08 |
| **C16** | 3.16 | LLM features, RAG, evaluation | promptfoo/deepeval + PI canaries + token budgets | 06, 08 |
| **C17** | 3.17 | Data pipelines and analytics | dbt build / great_expectations + sqlfluff | 08 |
| **C18** | 3.18 | Infrastructure as Code and Kubernetes | tofu validate + tflint + checkov + helm lint | 03, 08 |
| **C19** | 3.19 | Monitoring, alerts, SLOs | slo_calc.py + sloth + runbooks | 05 |
| **C20** | 3.20 | Test strategy and quality gates | test pyramid + testcontainers | 04 |
| **C21** | 3.21 | Smart contracts | forge test + slither + independent audit | 08 |
| **C22** | 3.22 | AI agents, skills, MCP servers | verify_agent_safety.py + guard_hook.py | 01, 06 |
| **C23** | 3.23 | Documentation, READMEs, changelog | check_docs.py + markdownlint + lychee + vale | 03 |
| **C24** | 3.24 | Local environment and git hooks | mise.toml + lefthook parity with CI | 03 |
<!-- END:classes -->

Tools per class are listed in [07](07_developer_tools_and_ecosystem_catalog.md) (column "Classes").
