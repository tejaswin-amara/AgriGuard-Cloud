# Reuse and FOSS Plan

Principle: **extend what exists, add only what the problem statement requires, and prefer FOSS.** Licences below are to the best of our knowledge — verify on each project's repository before the final report.

Process rules come from the engineering pipeline standard in `skills/pipeline/` (see [10-QUALITY-GATES](10-QUALITY-GATES.md)). Precedence when rules conflict: safety/legal, then explicit task instructions, then accepted ADRs, then codebase conventions, then standard defaults.

## 1. What we reuse from AgriGuard-AI (own code, MIT)

| Asset | Path | Use in Project 14 | Change needed |
|---|---|---|---|
| FastAPI app skeleton, routers, CORS, settings | `backend/app/main.py`, `core/config.py` | API host | Add `ingest`, `readings`, `alerts`, `devices` routers; skip `create_db_and_tables()` on the DynamoDB path |
| Health endpoint | `api/routes/health.py` | ALB health check target | Add dependency checks (DynamoDB reachable) |
| Farm model + farm setup page | `models/__init__.py`, `FarmSetup.tsx` | Farm/field registration | Move farm metadata to `agri_farms` (or keep SQLModel behind a repository interface) |
| Risk engine | `services/risk_engine.py` | Basis for alert rules (fungal pressure from humidity/temp, soil moisture) | Feed it simulated readings instead of provider weather |
| Provenance/Freshness badges | `ProvenanceBadge.tsx`, `FreshnessBadge.tsx` | Show `simulated` and data age | Add `simulated` quality value |
| Layout, routing, i18n, Tailwind, Biome, Playwright | `frontend/` | Dashboard shell, tests | New pages only |
| Open-Meteo provider | `services/external/providers/open_meteo.py` | Optional real-weather comparison | None |
| Docker + Compose | `Dockerfile`s, `docker-compose.yml` | Local stack and the EC2 runtime | Slim image; add nginx `/api` proxy; add simulator + DynamoDB local |
| CI: Ruff, pytest, Biome, Playwright, Gitleaks, Trivy, Dependabot | `.github/workflows/` | Quality gates | Add image build + push to ECR, `tofu validate/plan` |
| Runbooks, ADRs, threat model, security policy | `docs/` | Ops and report material | Add cloud-specific runbooks |
| `prometheus-client`, OpenTelemetry deps | `requirements.txt` | Optional local metrics | CloudWatch EMF is the graded path |

## 2. What we drop from the deployed image

`torch`, `torchvision`, `xgboost`, `scikit-learn`, `chromadb`, `sentence-transformers`, `ibm-watsonx-ai`. They bloat the image to multiple GB, slow Auto Scaling launches, and are not in the problem statement. Split requirements:

- `backend/requirements-core.txt` — fastapi, uvicorn, pydantic-settings, boto3, httpx
- `backend/requirements-ml.txt` — the AgriGuard AI models (unchanged, optional)
- `backend/requirements-dev.txt` — pytest, moto, ruff, locust

## 3. Known issues in the base repo to fix first (from its own AGENTS.md)

| Issue | Fix | Blocks |
|---|---|---|
| Frontend calls relative `/api/v1` but its Nginx has no proxy rule | Add `frontend/nginx.conf` with `location /api/ { proxy_pass http://backend:8000; }` | Any deployment |
| CI frontend Biome failure | `npx biome check --write .` and commit | Green CI |
| Startup calls `create_all` while Alembic exists | Not used on the DynamoDB path; Alembic stays for the Postgres fallback | Clarity |
| No authentication | Per-device API keys for ingestion; dashboard read-only for the demo; Cognito listed as future work | Security story |
| MinIO provisioned but unused | Remove from the cloud compose profile | Clutter |

## 4. New FOSS components

| Need | Choice | Licence (verify) | Why |
|---|---|---|---|
| Infrastructure as code | **OpenTofu** | MPL-2.0 | FOSS fork of Terraform, which moved to BUSL |
| AWS SDK | boto3 | Apache-2.0 | Standard |
| AWS mocking in tests | moto | Apache-2.0 | DynamoDB/CloudWatch tests without an account |
| Local DynamoDB | DynamoDB Local container or moto server | Free / Apache-2.0 | `docker compose` dev loop |
| Charts | Recharts | MIT | React time-series charts |
| Load testing | Locust | MIT | Triggers Auto Scaling for the demo |
| CloudWatch agent | amazon-cloudwatch-agent | Apache-2.0 | Memory/disk metrics, container logs |
| Lint / format / test | Ruff, pytest, Biome, Playwright | MIT / Apache-2.0 | Already in repo |
| Diagrams | Mermaid in Markdown | MIT | Renders on GitHub, versioned |

## 5. Repository strategy: build on this repository

The work lives **in `tejaswin-amara/agriguard-ai`**, on branch `cdis/cloud-platform`, and reaches `main` through reviewed pull requests. No second repository, no copy-paste of code. Why this is faster:

| What you already have in the repo | Time you do not spend |
| :-- | :-- |
| CI, security scans, PR template, CODEOWNERS file, issue templates | Setting up a pipeline and repository hygiene from nothing |
| Documentation system: ADRs 0001-0003, threat model, 7 runbooks, architecture docs | Inventing the document structure; the new ADRs, STRIDE model and runbooks extend the same folders |
| Frontend shell: routing, layout, Tailwind, Biome, Playwright, i18n | Building an app skeleton; the Field Monitor is one route and one folder |
| Provenance rule (never present synthetic data as observed) | Re-deciding the honesty rules; they are enforced in the API (`source: simulated`) and the UI badge |
| Domain vocabulary (farms, crops, risk rules such as fungal pressure) | Re-researching the domain; the alert rules mirror the existing risk logic |
| Docker, Compose, `.env.example`, `ruff.toml`, CHANGELOG conventions | Tooling decisions |

If the 1M1B internship submission on `main` must stay frozen, push the same branch to a fork instead; nothing else changes. Keep the cloud code isolated in its own folders (`backend/app/cloud`, `simulator`, `frontend/src/cloud`, `infra`) so a merge never touches the original application's modules.

### Reuse ledger (what was reused, what was rebuilt, what to reuse next)

| Asset | Status | Notes |
| :-- | :-: | :-- |
| CI workflows, PR template, CODEOWNERS file, issue templates | Reused, hardened | Base workflows now pinned by SHA with read-only permissions |
| Docs layout, ADR numbering (continues at 0004), runbooks | Reused and extended | New files only; base files untouched |
| Frontend shell (router, `Layout`, Tailwind, Biome, Playwright config) | Reused, fixed | One new route `/cloud`; build and lint repaired |
| Biome, ruff, `ruff.toml`, Compose conventions, CHANGELOG | Reused | `backend/ruff.toml` governs the new code |
| `risk_engine` fungal-pressure idea | Concept reused | Rule reimplemented as a pure function over stored readings because the original works on provider weather and imports the ML-heavy app package |
| FastAPI app and routers, SQLModel farms, Postgres | **Not reused** | The deployed image must exclude torch and ChromaDB (slow scale-out), and the readings store is DynamoDB (ADR-0004); the cloud service is a separate package with the same stack |
| `FreshnessBadge`, `ProvenanceBadge` | **Next** | The new page has its own SIMULATED badge; reuse the existing components once a `simulated` provenance value is added |
| Open-Meteo provider (`services/external`) | **Next** | Optional FR-9: real-weather overlay next to simulated readings; needs a thin adapter so the slim image stays slim |
| Farm setup page (`FarmSetup.tsx`) | **Next** | Could call the cloud `POST /farms` instead of the admin API |
| Playwright tests | **Next** | Add an e2e for `/cloud` against `docker-compose.cloud.yml` |

## 6. Target layout (additions marked NEW)

```
backend/app/api/routes/     health.py farm.py  ingest.py(NEW) readings.py(NEW) alerts.py(NEW) devices.py(NEW)
backend/app/repositories/   (NEW) base.py readings_dynamodb.py readings_postgres.py
backend/app/observability/  (NEW) metrics.py (EMF)  logging.py
simulator/                  (NEW) sensor_sim.py profiles.yaml Dockerfile
infra/tofu/                 (NEW) network.tf compute.tf data.tf observability.tf iam.tf variables.tf
infra/user-data/            (NEW) bootstrap.sh
frontend/src/pages/         Dashboard.tsx (extend)  FieldDetail.tsx(NEW)  Alerts.tsx(NEW)
loadtest/                   (NEW) locustfile.py
```

## Status after the build

| Item from section 3 | State |
| :-- | :-- |
| Nginx `/api` proxy | Done: `frontend/nginx.conf`, patched `frontend/Dockerfile` |
| Biome CI failure | Done: root cause fixed (tabs) plus hook dependencies, in the patch |
| Frontend build broken by Tailwind 4 | **New finding**, fixed: pinned to 3.4.19 |
| Requirements split and slim image | Done: `requirements-core.txt`, `requirements-dev.txt`, `backend/Dockerfile.cloud` (only `app/cloud` is copied) |
| `create_all` versus Alembic | Not used by the cloud app (DynamoDB tables come from OpenTofu or `ensure_tables`) |
| No authentication | Device keys for ingestion, admin token for registration; dashboard open (future: Cognito) |
| MinIO unused | Not part of `docker-compose.cloud.yml` |
