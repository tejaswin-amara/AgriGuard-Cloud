# Quality Gate Profiles per Archetype

`scripts/run_gate.py` (or `pipeline.py gate`) loads `catalog/gates.json`, detects archetypes and prints a PR evidence table. It is plan-only by default; `--run` executes only the allowlisted commands in `gates.json` for tools that are installed, never commands read from the scanned repository. Gates with a manual instruction are reported as `MANUAL` and must be run by the agent, with their output pasted as evidence.

## Common gates (every archetype)

| Gate | How | Required |
| :-- | :-- | :-: |
| Agent-safety scan | `verify_agent_safety.py --scan .` | yes |
| CI pins and permissions | `check_pins.py .` (plus `actionlint`, `zizmor --persona=pedantic` when installed) | yes |
| Secrets | `gitleaks dir --redact` and, before push, `gitleaks git --redact` | yes |
| Dependency vulnerabilities | `osv-scanner scan source -r .` | yes |
| Format, lint, types | the project's tools (Biome, Ruff, mypy, tsc, clippy, golangci-lint) | yes |
| Tests | the project's suite; paste the summary line | yes |

## Archetype additions

| Archetype | Additional gates |
| :-- | :-- |
| `web-api` | `lint_migration.py` when SQL migrations exist; Playwright E2E; API contract tests (OpenAPI via spectral + oasdiff, gRPC via buf); Lighthouse and axe-core for UI; timeouts, rate limits, idempotency keys; OpenTelemetry |
| `library` | architecture contracts (`import-linter`, dependency-cruiser, ArchUnit); public API docs build; semver and changelog check (`release_notes.py`) |
| `cli` | test on Linux, macOS and Windows; packaging and signing dry run; `--help` and exit-code tests |
| `data-ml` | `dbt build`, `great_expectations`, `sqlfluff`, `dvc status`; data contracts; evaluation set pinned |
| `infrastructure` | `tofu validate`, `tflint`, `checkov`; `helm lint` and `helm template --validate`; resource limits, probes, PodDisruptionBudgets, NetworkPolicies; no production apply by an agent (Tier 5) |
| `mobile-desktop` | Maestro flows; signing keys only in CI secrets; store-listing and permission review |
| `smart-contract` | `forge test` (fuzz and invariants), `slither`, pinned compiler, independent audit before mainnet |
| `systems-embedded` | Unity + CMock host HAL tests, `cppcheck`, ELF size budget, Renode smoke test, watchdog and fault-handling review |
| `ai-agent` | `verify_agent_safety.py --selftest` and `--scan`; promptfoo or deepeval suite with token and cost budgets; least-privilege tool review; MCP pinning; PI canaries against the agent itself |
| `docs` | `check_docs.py`, markdownlint-cli2, Vale, lychee, typos |
| `monorepo` | composite profile: run each affected package with its own archetype's gates; the strictest requirement wins; shared tooling configs are Rank 3 conventions |

## Evidence

Paste the table from `run_gate.py` (or `--out evidence.md`) into the PR using `templates/PR_EVIDENCE.md`. A failing required gate is reported with its fix, never skipped or disabled.
