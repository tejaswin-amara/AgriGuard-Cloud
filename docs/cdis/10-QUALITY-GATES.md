# Quality gates (pipeline standard)

Source: the engineering pipeline v3.2.0 bundle shipped in `skills/pipeline/`. Router output for this project: **C18 Infrastructure as Code** and **C19 Monitoring, alerts, SLOs**, on top of the web-api archetype.

## Archetype

Running `detect_archetype.py` on the unmodified AgriGuard-AI reports `data-ml` as primary, because `torch`, `scikit-learn` and `xgboost` are in `backend/requirements.txt`. After the requirements split ([reuse plan](01-REUSE-AND-FOSS-PLAN.md) §2) the expected result is `web-api`; add `infrastructure` once `infra/tofu/` exists. Re-run and record both results in the Sprint 0 PR; if `data-ml` still wins, the ML dependencies are still in the default install path.

## Required gates (fail the PR)

| Gate | Command | Where |
| :-- | :-- | :-- |
| Agent-safety scan | `python skills/pipeline/scripts/verify_agent_safety.py --scan . --fail-on critical` | lefthook, `gate.yml` |
| CI pins and permissions | `python skills/pipeline/scripts/check_pins.py .` | lefthook, `gate.yml` |
| Secrets | `gitleaks git --pre-commit --staged --redact` and `gitleaks dir --redact` | lefthook, `gate.yml` |
| Dependency vulnerabilities | `osv-scanner scan source -r .` | `gate.yml` |
| Python lint/format | `ruff check backend && ruff format --check backend` | CI |
| Frontend lint | `cd frontend && npx biome check .` | CI |
| Tests | `cd backend && pytest --cov`; `cd frontend && npx vitest run` | CI |
| E2E | Playwright (existing) | CI |
| IaC | `tofu fmt -check`, `tofu validate`, `tflint`, `checkov --skip-download` | `infra.yml` |

## Advisory gates (report, do not block until stable)

hadolint, Schemathesis against OpenAPI, `oasdiff breaking` for the API contract, yamllint, typos, Infracost, actionlint and zizmor, markdownlint and lychee for docs.

## Rules that apply to this project

- A failing required gate is fixed, never skipped or disabled.
- Tier 5 (any `tofu apply`, `destroy` or console action) is human-only; CI only runs `plan`, and `apply` sits behind an approved environment.
- Coverage: aim for branch coverage of 90% or more on core domain logic (validation, alert rules, key derivation), not on glue code.
- The PR template carries the gate table, rollback note and list of skipped checks; paste `evidence.md` into it.

## One-time setup

```bash
python skills/pipeline/scripts/tool_doctor.py .         # shows missing gate tools
python skills/pipeline/scripts/install_hooks.py . --write   # guard hook (dry run without --write)
python skills/pipeline/scripts/pin_actions.py .         # re-verify pins (dry run), then --write
python skills/pipeline/scripts/run_gate.py . --run --out evidence.md
```

## Added by the build

| Gate | Command | Where |
| :-- | :-- | :-- |
| Cloud backend and simulator tests, coverage at least 90% | `PYTHONPATH=backend python -m pytest backend/tests/cloud simulator/tests --cov=app.cloud --cov-fail-under=90` | `cloud-tests.yml` |
| Cloud lint and format | `ruff check` and `ruff format --check` on the new folders | `cloud-tests.yml` |
| Frontend lint, tests, build | `npx biome check .`, `npx vitest run`, `npm run build` | `cloud-tests.yml` |
| API contract drift | `test_cloud_openapi_drift.py` (regenerate with `python scripts/export_openapi.py`) | `cloud-tests.yml` |
| IaC and code agree on tables | `test_cloud_infra_drift.py` | `cloud-tests.yml` |

Root cause of the inherited Biome failure: the formatter was configured for spaces while every file uses tabs (30 files reported), plus three `useEffect` hook-dependency errors. The patch sets tabs and wraps the three loaders in `useCallback`, so the diff is small and behaviour is unchanged. Separately, `main` no longer built because a Dependabot bump moved Tailwind to v4; the patch pins 3.4.19 and Renovate holds major 4 back.
