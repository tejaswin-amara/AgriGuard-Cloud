# Implementation Plan

Deadlines were not provided; the plan uses relative weeks. Map them to the real calendar once the evaluation date is known.

## Ownership (proposed — swap freely)

| Member | Primary area |
|---|---|
| Tejaswin Amara | Backend ingestion/readings/alerts, repository layer, CI/CD, overall integration |
| Sai Ram Pragnay Murikipudi | AWS infrastructure (OpenTofu: network, ASG, ALB, IAM), CloudWatch, deployment runbook |
| Namish Aditya Vallala | Frontend dashboard, simulator, load/failure tests, report figures |

## Sprints (re-ordered: walking skeleton first, infra in parallel from day 1)

| Sprint | Goal | Exit criteria |
|---|---|---|
| **0** Foundation + skeleton (week 1) | Build on the existing repo (branch `cdis/cloud-platform`), fix base issues, split requirements, nginx proxy, green CI. **In parallel:** minimal OpenTofu (VPC, ALB, ASG, ECR) running the existing slim backend + `/health` | ALB URL serves `/api/v1/health` from an ASG instance; terminating an instance gets it replaced |
| **1** Data path (week 2) | Simulator → ingest → DynamoDB (local, then real table) → latest/readings APIs | FR-2, FR-3, FR-4 pass locally and against the deployed stack |
| **2** Dashboard + alerts (week 3) | Tiles, charts, alerts, provenance badges | FR-5..FR-8 e2e |
| **3** Network hardening (week 3–4) | Private subnets, endpoints, SG chaining, IAM least privilege, Flow Logs, HTTPS option | Network review checklist signed off |
| **4** Observability (week 5) | EMF metrics, agent, alarms, dashboard, SLOs | Drills D1–D6 produce evidence |
| **5** Hardening + tests (week 6) | Load from a separate generator, scale-out evidence, cost report | NFR-1..NFR-9 measured |
| **6** Report + demo (week 7) | Final report, diagrams, demo script, teardown rehearsal | Rehearsed 10-minute demo |

**MVP line (must ship):** skeleton, ingest, DynamoDB, dashboard tiles + one chart, alarms for 5xx / unhealthy hosts / ingest errors, scale-out evidence, network doc. **Stretch:** extra alert rules, MapLibre, Grafana, MkDocs, Floci, Infracost.

## Sprint 0 checklist (do this first)

1. Push branch `cdis/cloud-platform` (to this repository or a fork such as `AgriGuard-Cloud`), open a PR, add teammates, protect `main` (see [branch-protection](branch-protection.md)).
2. **Done on this branch** (commit `feat(frontend)`): Biome indent and hook fixes, Tailwind 3.4.19 pin, new dependencies, nginx proxy Dockerfile, `/cloud` route. Re-verify with `cd frontend && npm ci && npx biome check . && npx vitest run && npm run build`.
3. Add `frontend/nginx.conf` with `/api/` proxy; update `frontend/Dockerfile`.
4. Split `backend/requirements*.txt` (core / ml / dev); slim `backend/Dockerfile` (no `models/`, `rag/`).
5. Add `STORAGE_BACKEND`, `AWS_REGION`, `DDB_*` settings to `core/config.py` and `.env.example`.
6. Create `ReadingsRepository` interface + in-memory implementation for tests.
7. **Done on this branch:** `AGENTS.md` (base file kept at `docs/agriguard-base/AGENTS.md`), `skills/`, `renovate.json`, `lefthook.yml`, `mise.toml`, tool configs and workflows are committed; `.github/dependabot.yml` is removed (Renovate replaces it). Still to do: run `python skills/pipeline/scripts/pin_actions.py . --write` on the base `ci.yml` and `docker-build.yml`, `tool_doctor.py .`, `install_hooks.py . --write`, then `lefthook install`.
8. Import [BACKLOG.md](BACKLOG.md) as GitHub issues; add milestone per sprint.
9. Accept ADR-0004 to ADR-0007 (core-stack decisions need an accepted ADR before implementation); decide ADR-0008 (egress) and ADR-0009 (HTTPS).
10. Run the adoption gate with a `GITHUB_TOKEN` ([09](09-ADOPTION-GATE.md)) and generate hashed lockfiles.
11. Set up GitHub OIDC: an IAM role trusting the repo, variable `AWS_DEPLOY_ROLE_ARN`, environments `aws-dev` and `aws-dev-apply` (required reviewers on the latter).

## Definition of done

Conventional Commits · PR evidence block with the gate table · rollback noted · skipped checks listed · tests and docs updated · CI green · reviewed PR · no secrets · metrics/logs for new paths · CHANGELOG entry.

## Risks

| Risk | Likelihood | Mitigation |
|---|---|---|
| AWS cost overrun | Medium | Budget alarm at 80%, `t3.small` max, destroy after each demo, single NAT |
| Region/quota limits on new accounts | Medium | Request vCPU quota early; test launch in week 3 |
| No domain → no ACM cert | Medium | Demo on HTTP, document HTTPS design; or use a free subdomain |
| Image too large / slow scale-out | Low after split | Slim image, ECR in-region, measure launch time |
| Team members blocked on infra | Medium | Develop against DynamoDB Local until infra is ready |
| Scope creep into ML | Medium | Brief §3 exclusions |

## Status after this pack

| Sprint | State |
| :-- | :-- |
| 0 Foundation | Code and config committed on the branch (frontend fixes, slim image, compose, requirements, CI workflows). **You still do:** push the branch and open the PR, SSM admin token, OIDC bootstrap, repository variables, protect `main`, run the adoption gate with a token |
| 1 Data path | Implemented and tested locally: ingest, DynamoDB and in-memory repositories, latest and range APIs, simulator, compose profile |
| 2 Dashboard and alerts | Implemented and tested locally: alert rules, tiles, charts, alerts panel; Playwright e2e not written |
| 3 Network hardening | Written as OpenTofu (network, security groups, endpoints, flow logs, IAM); **not validated or applied** |
| 4 Observability | EMF metrics and logs implemented; agent config, alarms, SLO burn rates and dashboard written as code; **not applied** |
| 5 Hardening and tests | Not started: Locust file, load run, drills D1 to D7, Schemathesis, cost figures |
| 6 Report and demo | Outline, demo script and viva questions drafted ([12](12-REPORT-OUTLINE-AND-DEMO.md)); evidence checklist ready ([13](13-EVIDENCE-CHECKLIST.md)) |

The critical path now is infrastructure that has never run: the first `tofu validate` and the two-phase first deploy ([06](06-DEPLOYMENT-RUNBOOK.md)) are where surprises will appear. Do them early in the week, not the night before the demo.

## Fastest path through the existing repository

Order matters: each step uses something the repo already provides, so you spend time on cloud work, not scaffolding.

| Day | Do this | Uses from the repo |
| :-: | :-- | :-- |
| 1 | Push `cdis/cloud-platform`, open the PR, let `CI/CD`, `gate`, `cloud-tests` run, fix anything red | Existing CI plus the new gates |
| 1 | Run the local stack and the simulator; open `/cloud` | `docker-compose.cloud.yml`, existing frontend shell |
| 2 | Accept ADR-0004 to 0007; decide 0008 and 0009 | ADR folder and format |
| 2-3 | `tofu init && tofu validate`, fix attribute issues, deploy the walking skeleton (two-phase) | `infra/`, runbook |
| 3-4 | Seed data, point the simulator at the ALB, capture evidence E1 to E7 | Seed script, evidence checklist |
| 5 | Drills D1 to D7, Locust run from an in-region generator | Runbooks, `loadtest/` |
| 6 | Reuse next: provenance components, Open-Meteo overlay, Playwright e2e | Reuse ledger in [01](01-REUSE-AND-FOSS-PLAN.md) |
| 7 | Report, demo rehearsal, `tofu destroy` | [12](12-REPORT-OUTLINE-AND-DEMO.md), cost model |

Keep pull requests small (one concern each) so review stays quick and the base application's history stays readable.
