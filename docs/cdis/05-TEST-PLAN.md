# Test Plan

| Level | Tooling | Scope | Gate |
|---|---|---|---|
| Unit | pytest, moto | Validation, alert rules, repository (DynamoDB via moto, in-memory), auth | CI, coverage ≥ 70% on new code |
| API | pytest + httpx `TestClient` | Every endpoint in the [API contract](../api/api-contract.md), error shapes | CI |
| Frontend | Biome, Playwright | Dashboard renders tiles/charts from a mocked API; alerts ack | CI |
| Integration (local) | docker compose profile `local` | Simulator → API → DynamoDB Local → dashboard | Manual + CI nightly |
| Security | Gitleaks, Trivy (fs + image), `tofu validate`, manual SG review | No secrets, no HIGH/CRITICAL fixable CVEs, no public app tier | CI |
| Load | Locust | Ingest and dashboard mix | Before demo |
| Resilience | Drills D1–D5 ([observability](../architecture/observability.md)) | AZ/instance loss, bad data, silent pipeline | Before demo |

## Core cases

| ID | Case | Expected |
|---|---|---|
| T1 | Valid ingest | 202, item in DynamoDB, `source="simulated"` |
| T2 | Wrong/missing device key | 401, no write |
| T3 | Out-of-range value | 422/rejected entry, `ValidationRejects` +1 |
| T4 | Future/old timestamp | rejected |
| T5 | Batch of 101 | 413/422 |
| T6 | DynamoDB unavailable | 503, `DynamoDBWriteFailures` +1, simulator retries |
| T7 | Range query across two days | Two partition queries merged in order |
| T8 | Low-moisture sequence | `LOW_SOIL_MOISTURE` alert once, not per reading |
| T9 | No data for 3 intervals | `NODE_OFFLINE` alert |
| T10 | Duplicate reading (same device+ts) | Idempotent overwrite, counted once |

## Load profile (Locust)

Users ramp 0 → 200 over 5 min; mix 70% `POST /ingest/readings` (batch of 5), 25% `GET /farms/{id}/latest`, 5% range queries. Record: p50/p95/p99, error rate, instance count over time, CPU. Pass: p95 ingest < 300 ms at the sustained rate, error rate < 1%, scale-out observed, no throttles.

## Load-test realism (important)

- Run Locust from a **separate generator** in the same region (small instance), not a home network; residential bandwidth and latency will cap the load before the servers feel it.
- A burstable `t3` instance throttles to a baseline CPU share once credits run out, and unlimited mode (the T3 default; verify in the launch template) accrues surplus-credit charges. Record the credit mode, and judge scaling on request count per target as well as CPU.
- Organic traffic from the simulator is tiny, so scale-out will not happen without Locust. For the live demo, a deliberately low `RequestCountPerTarget` threshold makes scale-out visible within minutes; restore the real value afterwards and say so in the report.

## Acceptance evidence to collect

Screenshots: ALB target health, ASG activity history, CloudWatch dashboard before/during/after load, alarm email, DynamoDB items, VPC resource map, `tofu plan` summary.

## Implemented tests (this pack)

Run from the repository root: `PYTHONPATH=backend python -m pytest backend/tests/cloud simulator/tests --cov=app.cloud`; frontend: `cd frontend && npx vitest run`.

| Suite | Tests | What it proves |
| :-- | :-: | :-- |
| `test_cloud_repository_contract.py` | 12 (6 cases x memory and moto DynamoDB) | One storage contract for both repositories: farms, devices, monotonic `LATEST`, idempotent writes, multi-day ranges, GSI queries, alert dedupe and ack |
| `test_cloud_dynamodb_specifics.py` | 2 | TTL attribute and value, `LATEST` kept out of the GSI, `ping` |
| `test_cloud_alerts.py` | 8 (3 property-based) | Rules, thresholds, order independence, no alert inside the safe band, sustained heat always alerts |
| `test_cloud_security_observability.py` | 7 | Key hashing, admin fail-closed, cache expiry, rate limit window, EMF shape, JSON logs |
| `test_cloud_api.py` | 21 (2 property-based) | Auth, partial acceptance, limits, 413/422/429/503, metrics emitted, rotation, offline check, error shape, health semantics |
| `test_cloud_openapi_drift.py` | 1 | `docs/api/openapi.json` equals what the code serves |
| `test_cloud_infra_drift.py` | 1 | `infra/tofu/data.tf` matches the table definitions in code |
| `simulator/tests` | 10 | Value bounds for a week, determinism, scenarios, backoff, retry rules, request shape |
| `frontend/src/cloud/*.test.*` | 8 | Range windows, formatting, SIMULATED labelling, empty and error states |

Backend and simulator: 62 tests, 98% line coverage of `app.cloud`. Locust profile: `loadtest/locustfile.py` (70% ingest, 25% latest, 5% trends), smoke-run locally with 0 failures; the real run happens from an in-region generator. Not yet done: Playwright for `/cloud`, Schemathesis run, failure drills against AWS (D1 to D7).
