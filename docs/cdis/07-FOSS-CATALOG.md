# FOSS Catalogue — what to adopt, where, and how

> Every tool here must pass the adoption gate in [09-ADOPTION-GATE.md](09-ADOPTION-GATE.md) before it enters the repo. Pinned versions are in that file, `backend/requirements-*.txt` and `frontend-deps.txt`.

Rule: **adopt before you build.** Each row says what it replaces, where it plugs into the AgriGuard-AI codebase, and the first command. Licences are from memory of each project's repo; confirm in the final report. ✅ = in the repo already, ➕ = new.

## 0. Tiering — avoid tool sprawl

Every tool costs learning time. Adopt in this order and stop when the sprint is full.

| Tier | Tools | Rule |
|---|---|---|
| **1 — adopt now** | OpenTofu, boto3, moto, DynamoDB Local, Recharts, TanStack Query, date-fns, Locust, Vitest | On the critical path; **already used in this pack** |
| **2 — if time** | shadcn/ui, Schemathesis, Checkov, tflint, openapi-typescript, Infracost, hadolint | Quality and polish; Checkov and tflint run in `infra.yml` |
| **3 — stretch / skip** | Grafana, MapLibre, MkDocs Material, Floci, Pandoc, release-please, dive | Only after the MVP line in the implementation plan |

## 1. Do NOT use

| Tool | Why | Use instead |
|---|---|---|
| LocalStack | Since March 2026 the community image was replaced by one that needs an account and auth token, and the open-source repo was archived | moto (unit tests), DynamoDB Local (compose), Floci (MIT, optional full emulator) |
| Terraform | BUSL licence, not FOSS | OpenTofu (same HCL, same registry modules) |
| MinIO in the cloud compose profile | Unused by this project | Remove it |
| Heavy ML deps in the deployed image | Slow scale-out | Keep in `requirements-ml.txt` only |

## 2. Backend

| Need | Adopt | Licence | Plug-in point | How |
|---|---|---|---|---|
| API framework, validation | FastAPI, Pydantic ✅ | MIT | `backend/app` | Add routers `ingest`, `readings`, `alerts`, `devices` |
| AWS access | boto3 ➕ | Apache-2.0 | `repositories/readings_dynamodb.py` | `boto3.resource("dynamodb")`; sync `def` endpoints run in FastAPI's threadpool |
| CloudWatch custom metrics | **stdlib EMF line** (ADR-0010) | n/a | `backend/app/cloud/observability.py` | `emit_metrics(...)` prints one JSON line; the awslogs driver ships it and CloudWatch extracts the metrics. Replaced aws-embedded-metrics (about 30 lines, tested) |
| Structured JSON logs | **stdlib `logging` + JSON formatter** | n/a | `observability.py` | `request_id` in a context variable, extras become JSON fields. Replaced structlog |
| Retries / backoff | **stdlib** (simulator) | n/a | `simulator/sensor_sim.py` | Exponential backoff with full jitter, retries only 429/5xx. Replaced tenacity |
| Rate limiting on ingest | **stdlib sliding window** | n/a | `security.py` | Per device per instance. Replaced slowapi; a shared limiter (WAF or ALB rules) is future work |
| Simulated signals | numpy ✅ (via ML deps) / Faker ➕ | BSD / MIT | `simulator/sensor_sim.py` | Daily sine cycle + Gaussian noise + injected faults (dropouts, spikes) |
| Weather overlay (real data) | Open-Meteo provider ✅ | own code | `services/external/providers/open_meteo.py` | Optional panel, labelled real |
| Alert logic | `risk_engine.py` ✅ | own code | `services/alerts.py` | Reuse humidity/temperature fungal rule |
| Lint/format | Ruff ✅ | MIT | CI | Already gated |
| Tests | pytest ✅, **moto** ➕, pytest-cov ➕ | MIT / Apache-2.0 | `backend/tests/` | `@mock_aws` fixture creates tables, no AWS account |
| API contract testing | **Schemathesis** ➕ | MIT | CI job | `schemathesis run http://localhost:8000/api/v1/openapi.json` fuzzes every endpoint from the OpenAPI spec |
| Load test | Locust ➕ | MIT | `loadtest/locustfile.py` | `locust -f loadtest/locustfile.py --host http://<alb>` |

## 3. Frontend

| Need | Adopt | Licence | Plug-in point | How |
|---|---|---|---|---|
| UI shell, routing, i18n, Tailwind, Biome, Playwright ✅ | existing | MIT | `frontend/` | Keep |
| Ready-made components (cards, tabs, tables, badges, skeletons, toasts) | **shadcn/ui** ➕ | MIT | `src/components/ui/` | `npx shadcn@latest init`, then `add card tabs badge table skeleton sonner` (components are copied into the repo; check Tailwind v3 setup in its docs since the repo uses Tailwind 3.4) |
| Charts | **Recharts** ➕ | MIT | `FieldDetail.tsx` | `npm i recharts`; `<LineChart>` for 1 h / 24 h / 7 d |
| Polling + caching | **TanStack Query** ➕ | MIT | `src/services/` | `useQuery({queryKey, queryFn, refetchInterval: 10000})` replaces hand-written `useEffect` loaders in `Dashboard.tsx` |
| Typed API client from the contract | **openapi-typescript** ➕ | MIT | `src/types/api.d.ts` | `npx openapi-typescript http://localhost:8000/api/v1/openapi.json -o src/types/api.d.ts` — frontend types can never drift from FastAPI |
| Dates | date-fns ➕ | MIT | Charts, freshness | `formatDistanceToNow` for the data-age badge |
| Icons | lucide-react ✅ | ISC | Tiles | Already installed |
| Component tests | Vitest + Testing Library ➕ | MIT | `frontend/src/**/*.test.tsx` | Fast tests beside Playwright e2e |
| Map of fields (optional) | MapLibre GL JS ➕ | BSD-3 | `FarmSetup.tsx` | Stretch; skip if time is short |

## 4. Infrastructure and cloud

| Need | Adopt | Licence | Plug-in point | How |
|---|---|---|---|---|
| IaC engine | **OpenTofu** ➕ | MPL-2.0 | `infra/tofu/` | `tofu init && tofu plan` |
| Pre-built AWS modules | terraform-aws-modules (not used) | Apache-2.0 | n/a | Evaluated and skipped: the stack is small and hand-written resources are easier to explain and pin (ADR-0006) |
| VPC / subnets / routes | **Write by hand** (not the module) | — | `network.tf` | The course grades network design and address allocation; ~120 lines of resources you can explain. Use the `vpc` module only if time runs out and document the inputs |
| IaC linting | tflint ➕ | MPL-2.0 | CI | `tflint --recursive` |
| IaC security scan | **Checkov** ➕ (and Trivy config ✅) | Apache-2.0 | CI | `checkov -d infra/tofu` — catches open SGs, unencrypted volumes |
| Cost estimate in PRs | Infracost ➕ | Apache-2.0 | CI | `infracost breakdown --path infra/tofu`; evidence for the cost section |
| Local DynamoDB | DynamoDB Local ➕ (free, AWS-provided) | Free | `docker-compose.yml` | See §7 |
| Full local AWS emulator (optional) | Floci ➕ | MIT | compose profile `emu` | Only if you want ALB/ASG-like behaviour locally; not required |
| Containers | Docker, Compose, Buildx ✅ | Apache-2.0 | everywhere | — |
| Dockerfile lint | hadolint ➕ | GPL-3.0 (tool only) | CI | `hadolint backend/Dockerfile` |
| Image size inspection | dive ➕ | MIT | local | Prove the slim image |
| Reverse proxy in the frontend container | nginx ✅ | BSD-2 | `frontend/nginx.conf` | `/api/` proxy, gzip, cache headers |
| Host metrics/logs agent | amazon-cloudwatch-agent ➕ | Apache-2.0 | `infra/user-data/bootstrap.sh` | JSON config: mem, disk, log files |
| CI → AWS auth | aws-actions/configure-aws-credentials ➕ | MIT | `.github/workflows/deploy.yml` | **GitHub OIDC role, no long-lived keys in secrets** |
| Build + push images | docker/build-push-action, aws-actions/amazon-ecr-login ➕ | Apache-2.0 / MIT | same | Tag with `${{ github.sha }}` |
| Tofu in CI | opentofu/setup-opentofu ➕ | MPL-2.0 | same | `tofu plan` on PR, `apply` on manual approval |
| Secret scanning, image scanning, deps | Gitleaks, Trivy, Dependabot ✅ | MIT / Apache-2.0 | CI | Keep |

## 5. Observability extras (bonus, after the graded CloudWatch work)

| Tool | Licence | Use |
|---|---|---|
| Grafana OSS | AGPL-3.0 (policy: REVIEW when hosted) | Optional second dashboard with the CloudWatch data source; run locally from compose, not on the ASG |
| Prometheus client ✅ | Apache-2.0 | Already a dependency; expose `/metrics` for local dev only |
| OpenTelemetry ✅ | Apache-2.0 | Already a dependency; add traces only if there is time |

## 6. Docs, diagrams, report

| Need | Adopt | Licence | How |
|---|---|---|---|
| Architecture diagrams as code | Mermaid ✅ (used in the pack), **diagrams** (Python + Graphviz) ➕ | MIT | `diagrams` renders an AWS-icon PNG for the report from a short script |
| Hand-drawn AWS diagram | draw.io | Apache-2.0 | Export SVG into `docs/` |
| Docs website | MkDocs Material ➕ | MIT | `mkdocs serve` over `docs/`, optional GitHub Pages |
| Demo / viva slides from Markdown | **Marp** ➕ | MIT | Write `docs/demo/slides.md`, export PDF/PPTX |
| Report to PDF/DOCX | Pandoc ➕ | GPL-2.0+ | `pandoc docs/cdis/*.md -o report.docx` as a first draft |
| Changelog/versioning | release-please ➕ | Apache-2.0 | Uses the Conventional Commits you already follow |
| Reference patterns only | `fastapi/full-stack-fastapi-template` | MIT | Read for project layout, tests and Docker patterns; do **not** merge it |

## 7. Copy-paste setup

Dependencies: use the pinned files in this pack, `backend/requirements-core.txt`, `backend/requirements-dev.txt` and `frontend-deps.txt` (exact versions, 14-day cooldown applied; see [09](09-ADOPTION-GATE.md)). Do not use `>=` ranges.

`docker-compose.yml` additions (local profile)

```yaml
  dynamodb-local:
    image: amazon/dynamodb-local
    command: -jar DynamoDBLocal.jar -sharedDb -inMemory
    ports: ["8001:8000"]
    profiles: ["local"]
  simulator:
    build: ./simulator
    environment:
      SIM_API_BASE: http://backend:8000/api/v1
      SIM_INTERVAL_SECONDS: "10"
    depends_on: [backend]
    profiles: ["local"]
```

CI jobs to add: `schemathesis` (against the API in compose), `checkov`, `tflint`, `hadolint`, `infracost` (PR comment), `deploy` (OIDC → ECR push → `tofu plan`).

## 8. Adoption order (maps to the sprints)

| Sprint | Adopt |
|---|---|
| 0 | OpenTofu, Checkov, tflint, hadolint, split requirements, GitHub OIDC role |
| 1 | boto3, moto, DynamoDB Local, hypothesis (done), stdlib simulator (done) |
| 2 | TanStack Query, openapi-typescript, shadcn/ui, Recharts, date-fns, Vitest, Schemathesis |
| 3 | Infracost, docker/build-push-action (done), OIDC deploy (done) |
| 4 | amazon-cloudwatch-agent (done: memory and disk), EMF via stdlib (done) |
| 5 | Locust, optional Grafana |
| 6 | MkDocs Material, Marp, `diagrams`, Pandoc |

## 9. Estimated effort saved vs building from scratch

| Piece | Built from scratch | With FOSS |
|---|---|---|
| Frontend dashboard UI and charts | Custom components and chart code | shadcn/ui + Recharts + TanStack Query |
| API type definitions | Hand-written, drift-prone | Generated from OpenAPI |
| ALB/ASG/alarms IaC | Many resource blocks | Registry modules with your own variables |
| Metrics pipeline | PutMetricData plumbing | EMF via log line |
| API fuzz/contract tests | Hand-written cases | Schemathesis generated |
| Viva slides and report | Manual | Marp and Pandoc from the docs |

No hour figures are claimed; measure your own velocity at the end of Sprint 1.


## What changed during the build

| Planned | Built | Why |
| :-- | :-- | :-- |
| aws-embedded-metrics, structlog, tenacity, slowapi | stdlib code with tests | Reuse ladder: under 150 lines in total, four fewer packages for the adoption gate and the supply chain (ADR-0010) |
| terraform-aws-modules | Hand-written resources | Smaller surface, graded network design (ADR-0006) |
| Tailwind as in the base repo | Pinned to 3.4.19 | Upstream `main` moved to v4 while config and CSS use v3 syntax, so the frontend did not build; Renovate now blocks v4 until a migration PR |
| Vitest and Testing Library install | Needed `--legacy-peer-deps` plus explicit `react-is` and `@testing-library/dom` | npm 10 failed resolving the peer tree; the explicit peers are pinned in `package.json` |