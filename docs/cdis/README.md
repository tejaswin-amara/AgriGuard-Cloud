# Project 14 — Cloud monitoring platform (CDIS 25CS2206E)

This folder is the plan, evidence and operating guide for the cloud platform built on top of AgriGuard AI. Code lives in `backend/app/cloud`, `simulator/`, `frontend/src/cloud`, `infra/` and `loadtest/`. All sensor data is simulated.

## What was verified, and what was not

| Area | Verified | How |
| :-- | :-: | :-- |
| Backend API, repositories, alerts, security, metrics | Yes | 52 tests, 98% line coverage of `app.cloud` |
| DynamoDB behaviour | Against a mock | `moto`; real DynamoDB Local and AWS not exercised |
| Simulator and load profile | Yes | 10 tests; Locust smoke run, 0 failures; end-to-end run against a local server |
| Dashboard | Yes | Biome clean, 8 tests, production build |
| Existing AgriGuard AI backend tests | **No** | They need the ML stack (torch, ChromaDB); not run |
| OpenTofu | Format only | **`tofu validate` not run** (provider registry unreachable); expect small fixes |
| Docker images and compose | **No** | Not built |
| AWS deployment, scaling, alarms, drills | **No** | Nothing applied to an account |
| Adoption gate (licence, maintenance, Scorecard) | **No** | GitHub API rate limit; licences expected, not verified |

## Run it locally

```bash
pip install -r backend/requirements-dev.txt
PYTHONPATH=backend python -m pytest backend/tests/cloud simulator/tests --cov=app.cloud
cd frontend && npm ci && npx biome check . && npx vitest run && npm run build
```

Without Docker: `cd backend && STORAGE_BACKEND=memory ADMIN_TOKEN=x uvicorn app.cloud.main:create_app --factory`, register a farm and devices with `scripts/seed-demo.sh`, run `python simulator/sensor_sim.py --api http://localhost:8000/api/v1 --devices simulator/devices.json`, and open the dev server at `/cloud`. With Docker: `ADMIN_TOKEN=x docker compose -f docker-compose.cloud.yml --profile local up --build` (UI on port 8080).

## Read in this order

| # | File | Why |
| :-: | :-- | :-- |
| 1 | `08-PLAN-REVIEW.md` | Findings, what changed, open questions |
| 2 | `00-PROJECT-BRIEF.md` | Scope, requirement traceability, assumptions |
| 3 | `04-IMPLEMENTATION-PLAN.md` | Sprints, owners, status, Sprint 0 checklist |
| 4 | `../architecture/adr/0004` to `0010` | Decisions to accept; 0008 and 0009 are still open |
| 5 | `../architecture/aws-architecture.md`, `network-design.md`, `data-model.md` | Design |
| 6 | `../api/api-contract.md`, `../api/openapi.json` | API |
| 7 | `../architecture/observability.md`, `slo.md`, `threat-model-cdis.md` | Monitoring and security |
| 8 | `06-DEPLOYMENT-RUNBOOK.md`, `../runbooks/cdis-operations.md` | Deploy, operate, tear down |
| 9 | `10-QUALITY-GATES.md`, `09-ADOPTION-GATE.md`, `07-FOSS-CATALOG.md` | Gates and tool choices |
| 10 | `11` to `15`, `BACKLOG.md` | Cost, report and demo, evidence, DORA, pin record, issues |

## Still needs you

AWS account type and budget, rubric and dates, domain or CloudFront choice, team number and section; first `tofu validate` and deploy; Docker build; adoption gate with a `GITHUB_TOKEN`; hashed lockfiles; real load run, drills D1 to D7, cost figures, and the report.
