# Initial Backlog (import as GitHub issues)

Labels: `area:backend` `area:frontend` `area:infra` `area:obs` `area:docs` `area:test` · estimates S/M/L.

## Sprint 0
- [ ] S0-8 Walking skeleton: minimal OpenTofu (VPC, ALB, ASG, ECR) serving `/api/v1/health` from the slim image (L) `area:infra` — *written, not yet applied or run; verify with `tofu validate` and a first deploy*
- [ ] S0-9 Decide NAT option and account type; add budget alarm (S) `area:infra`
- [ ] S0-10 Set real GitHub handles in CODEOWNERS (S) `area:docs`
- [ ] S0-1 Push `cdis/cloud-platform`, open the PR, protect main, add collaborators (S) `area:docs`
- [x] S0-2 Fix Biome CI failure (S) `area:frontend`
- [x] S0-3 Add nginx `/api` reverse proxy to frontend image (S) `area:frontend`
- [x] S0-4 Split requirements; slim backend image (M) `area:backend`
- [x] S0-5 Config + `.env.example` for storage/AWS (S) `area:backend`
- [x] S0-6 `ReadingsRepository` interface + in-memory impl (M) `area:backend`
- [x] S0-7 Update AGENTS.md / README / CHANGELOG for the cloud project (S) `area:docs`

## Sprint 1
- [x] S1-1 DynamoDB repository (readings, LATEST) + moto tests (M) `area:backend`
- [x] S1-2 Device registry + API-key auth dependency (M) `area:backend`
- [x] S1-3 `POST /ingest/readings` with validation + error metric hook (M) `area:backend`
- [x] S1-4 Latest / range / farm-aggregate endpoints (M) `area:backend`
- [x] S1-5 Simulator with daily cycles, noise, faults, retry/backoff (M) `area:test`
- [x] S1-6 Compose profile `local` (backend, frontend, DynamoDB Local, simulator) (S) `area:infra`

## Sprint 2
- [x] S2-1 Alert engine reusing risk_engine concepts + 4 rules (M) `area:backend`
- [x] S2-2 Dashboard tiles with provenance/freshness badges (M) `area:frontend`
- [x] S2-3 Time-series charts with range switch (Recharts) (M) `area:frontend`
- [x] S2-4 Alerts page + acknowledge (S) `area:frontend`
- [ ] S2-5 Playwright e2e for dashboard (S) `area:test`

## Sprint 3
- [ ] S3-1 OpenTofu: VPC, subnets, route tables, IGW, NAT, endpoints (L) `area:infra` — *written, not yet applied or run; verify with `tofu validate` and a first deploy*
- [ ] S3-2 Security groups, NACLs, IAM roles/instance profile (M) `area:infra` — *written, not yet applied or run; verify with `tofu validate` and a first deploy*
- [ ] S3-3 ECR repos + CI job to build/push images (M) `area:infra` — *written, not yet applied or run; verify with `tofu validate` and a first deploy*
- [ ] S3-4 Launch Template + user-data bootstrap (M) `area:infra` — *written, not yet applied or run; verify with `tofu validate` and a first deploy*
- [ ] S3-5 ALB, target group, listeners, health check (M) `area:infra` — *written, not yet applied or run; verify with `tofu validate` and a first deploy*
- [ ] S3-6 ASG + target-tracking policies + instance refresh (M) `area:infra` — *written, not yet applied or run; verify with `tofu validate` and a first deploy*
- [ ] S3-7 DynamoDB tables, TTL, PITR via tofu (S) `area:infra` — *written, not yet applied or run; verify with `tofu validate` and a first deploy*

## Sprint 4
- [x] S4-1 EMF metrics + JSON logging (M) `area:obs`
- [ ] S4-2 CloudWatch agent config (memory, disk, logs) (M) `area:obs` — *written, not yet applied or run; verify with `tofu validate` and a first deploy*
- [ ] S4-3 Alarms + SNS email (M) `area:obs` — *written, not yet applied or run; verify with `tofu validate` and a first deploy*
- [ ] S4-4 `agri-monitor-overview` dashboard as code (M) `area:obs` — *written, not yet applied or run; verify with `tofu validate` and a first deploy*
- [ ] S4-5 Run drills D1–D5, capture screenshots (M) `area:test`

## Sprint 5–6
- [ ] S5-4 Load generator instance in-region; record T3 credit mode (S) `area:test`
- [ ] S5-5 Drill D6 (PITR restore) and D7 (Flow Logs review) (S) `area:test`
- [ ] S5-1 Locust scenarios + scale-out evidence (M) `area:test`
- [ ] S5-2 Security review vs threat model; update `docs/architecture/threat-model.md` (M) `area:docs`
- [ ] S5-3 Cost report and teardown rehearsal (S) `area:infra`
- [ ] S6-1 Final report, diagrams, demo script (L) `area:docs`


## Added during the build

- [ ] S0-11 Run `git apply patches/0001-frontend-fixes.patch`, then `cd frontend && npm ci && npx biome check . && npx vitest run && npm run build` (S) `area:frontend`
- [ ] S0-12 Create the SSM admin token and run `infra/bootstrap` (OIDC roles); set repository variables (S) `area:infra`
- [ ] S0-13 Apply `.gitignore.cdis` entries; set CODEOWNERS from `CODEOWNERS.template` (S) `area:docs`
- [ ] S2-6 Playwright e2e for `/cloud` against the compose stack (S) `area:test`
- [ ] S3-8 First real `tofu init && tofu validate`; fix provider attribute issues (M) `area:infra`
- [ ] S4-6 Schedule `POST /internal/check-offline` (EventBridge Scheduler or cron) (S) `area:infra`
- [x] S5-6 `loadtest/locustfile.py` for the ingest and dashboard mix (M) `area:test`
- [ ] S5-7 Replace in-process rate limiting with a shared control if the demo needs it (M) `area:infra`
