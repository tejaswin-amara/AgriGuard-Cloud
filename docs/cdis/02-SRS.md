# Software Requirements Specification

Priority: **M** must (graded), **S** should, **C** could.

## Functional requirements

| ID | Requirement | Pri | Acceptance test |
|---|---|---|---|
| FR-1 | Register a farm with fields and sensor nodes (device id, field, crop) | M | `POST /farms`, `POST /devices` return 201; visible in dashboard |
| FR-2 | Simulator emits readings every N seconds per node with realistic daily cycles and occasional faults | M | 3 farms × 4 nodes produce readings continuously for 1 h |
| FR-3 | Ingestion API validates, authenticates (device API key) and stores readings | M | Valid → 202; bad key → 401; out-of-range → 422 and `ProcessingErrors` metric +1 |
| FR-4 | Readings carry `source="simulated"`, `received_at`, `device_id`, `farm_id` | M | Present on every item and API response |
| FR-5 | Dashboard shows latest soil moisture, temperature, humidity per field with freshness and provenance badges | M | Playwright e2e |
| FR-6 | Dashboard shows time-series charts for 1 h / 24 h / 7 d | M | Range switch returns correct window |
| FR-7 | Alert rules: low soil moisture, heat stress, high-humidity fungal pressure, node offline | M | Simulator fault profile triggers each alert |
| FR-8 | Alerts list with severity, field, time, acknowledged flag | S | `GET /alerts` |
| FR-9 | Optional comparison with real weather (Open-Meteo) clearly labelled as real | C | Badge shows provider |
| FR-10 | Data retention: raw readings expire after 90 days (TTL) | S | TTL attribute set |

## Non-functional requirements

| ID | Category | Requirement | Measure |
|---|---|---|---|
| NFR-1 | Availability | Survive loss of one AZ or one instance | Kill an instance → ALB keeps serving, ASG replaces it |
| NFR-2 | Scalability | Scale out under load | Locust ramp drives CPU > 50% → instance count increases |
| NFR-3 | Performance | p95 ingest latency < 300 ms and dashboard query < 500 ms at 50 req/s | Locust report |
| NFR-4 | Security | No public IPs on app/data tiers; least-privilege IAM; secrets not in git | Network review + Gitleaks |
| NFR-5 | Observability | Health, error and utilization visible in one CloudWatch dashboard; alarms notify by email | Alarm drill |
| NFR-6 | Cost | Stays within student budget; teardown documented | Budget alarm; `tofu destroy` |
| NFR-7 | Maintainability | CI green (Ruff, pytest, Biome, Playwright, Trivy, Gitleaks); IaC reproducible | Pipeline |
| NFR-8 | Portability | Whole stack runs locally with `docker compose` and no AWS account | Compose profile `local` |

| NFR-9 | Service levels | Targets (measured during the load test): availability 99.5% of 1-minute ALB checks, ingest success ≥ 99% excluding rejected input, p95 ingest < 300 ms | CloudWatch dashboard over the test window |

## Actors

Farmer (read dashboards, acknowledge alerts) · Sensor node / simulator (write readings) · Operator (deploy, monitor — the team) · Evaluator (reviews the architecture and demo).
