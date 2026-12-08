# Plan Review — gaps found and what changed

Status: ✅ applied in this pack · ❓ needs your input.

| # | Finding | Impact | Status | Where |
|---|---|---|---|---|
| 1 | **AWS account type and cost were assumed.** New accounts since 15 Jul 2025 get $100 credits plus up to $100 more; the Free plan closes the account after 6 months or when credits run out. A forgotten NAT gateway still bills | High | ✅ assumption rewritten; ❓ confirm which account you have | brief A2 |
| 2 | **University lab accounts** often restrict IAM (no creating roles) and some services, which would break `iam.tf` | High | ❓ ask the guide; keep an `existing_instance_profile` variable in tofu | brief A2 |
| 3 | **Infra risk was in Sprint 3.** Deploy a walking skeleton (ALB + ASG + health endpoint) in week 1 and build features on it | High | ✅ sprints re-ordered, MVP line added | implementation plan |
| 4 | **Alert state was undefined** for stateless, replaceable instances; duplicates possible | High | ✅ query last N readings + conditional put | data model |
| 5 | **Offline detection used a table scan** | Medium | ✅ `last_seen` on device item | data model |
| 6 | **Device keys over plain HTTP** if there is no domain | High | ✅ three HTTPS options (CloudFront, imported cert, documented gap) | brief A5 |
| 7 | **Load test from a home network will not stress the servers**; T3 credits skew CPU results | High | ✅ separate generator, credit-mode note, demo threshold | test plan |
| 8 | **NAT choice affects cost and the abstract's wording** | Medium | ✅ options table | network design 3b |
| 9 | **No network evidence.** Add VPC Flow Logs and a drill | Medium | ✅ | network 3c, observability D7 |
| 10 | **No service levels**; "healthy" was undefined | Medium | ✅ NFR-9 | SRS |
| 11 | **Alarms had no runbooks**; three alarms = three emails | Medium | ✅ runbook links + composite alarm | observability 5b |
| 12 | **No restore drill** for the database | Low | ✅ D6 | observability |
| 13 | **Tool sprawl**: ~60 tools is too many for a 3-person, ~7-week project | High | ✅ tiering | FOSS catalogue §0 |
| 14 | **Auth lookup doubles DynamoDB reads** | Low | ✅ 60 s in-process cache | data model |
| 15 | **GSI hot key and TTL lag** are known limits | Low | ✅ documented | data model |
| 16 | **Simulator location** undefined | Low | ✅ A7 | brief |
| 17 | **Grading rubric, deadline, team number, section unknown**; plan uses relative weeks and guessed marks emphasis | High | ❓ share the rubric/schedule and I will map documents to it | — |
| 18 | `CODEOWNERS` in the base repo is the placeholder `@team` | Low | ❓ set to real GitHub handles in Sprint 0 | repo |
| 19 | **Report outline and demo script** do not exist yet | Medium | ❓ say the word and I will draft both once the rubric is known | — |
| 20 | Abstract says "NAT gateway" and "health checks"; keep the final design consistent with it or edit the abstract | Low | ❓ revisit after Sprint 0 | abstract |
| 21 | **Pipeline standard not applied.** ADRs lacked "Do nothing" options, measured drivers and reversal plans; no STRIDE model, SLOs, evidence template or adoption record | High | ✅ ADR-0004..0009 rewritten, threat model, SLO, quality gates, adoption record, PR evidence | adr/, threat-model-cdis, slo, 09, 10 |
| 22 | **Base-repo collisions** would overwrite files on unzip (AGENTS.md, PR template, runbooks, threat model); Dependabot and Renovate would both open PRs | Medium | ✅ renamed or flagged; AGENTS.md replacement is intentional | plan Sprint 0 §7 |
| 23 | **Archetype misdetected** as data-ml because ML packages sit in the default requirements | Medium | ✅ requirements split plus a re-run check | quality gates |
| 24 | **Adoption gate could not run here** (GitHub API rate limit); licence verdicts are expected, not verified | Medium | ❓ run `check_dependency.py` with a token | 09 |
| 25 | **CI auth**: long-lived AWS keys would break the Tier-5 rule | High | ✅ OIDC role, plan in CI, apply behind an approved environment | deploy.yml |
| 26 | **Upstream `main` did not build**: a merged Dependabot bump moved Tailwind to v4 while the config and CSS use v3 syntax | High | ✅ pinned to 3.4.19; Renovate blocks v4 | patch, renovate.json |
| 27 | **Biome failure had two causes**: formatter set to spaces while all code uses tabs (30 files), and three `useEffect` dependency errors | Medium | ✅ tab config plus `useCallback` wrappers, behaviour unchanged | patch |
| 28 | **ALB health check depended on DynamoDB** in the first design, so a shared outage would drain every target | High | ✅ `/health` is liveness; `/health/ready` for monitoring | api-contract, compute.tf |
| 29 | **First deploy chicken-and-egg**: the ASG boots instances before any image exists in ECR | High | ✅ two-phase apply documented | deployment runbook |
| 30 | **CI used one AWS role for plan and apply** | High | ✅ separate plan and apply roles, apply behind an approved environment | infra/bootstrap, deploy.yml |
| 31 | **Key revocation latency** from the device cache (up to 60 s) | Low | ✅ documented, configurable, tested | threat model, ADR-0010 |
| 32 | **Four planned runtime libraries were not needed** | Medium | ✅ replaced by tested stdlib code; fewer dependencies to vet | ADR-0010, FOSS catalogue |
| 33 | **Infrastructure code has never been validated or applied** (provider registry unreachable where it was written) | High | ❓ run `tofu init && tofu validate` first and fix small attribute issues | plan, runbook |
| 34 | **The build sandbox was reset once mid-build**; everything was recreated from the saved pack and re-verified | Info | ✅ all tests re-run on the final files | n/a |
| 35 | **Strategy changed to build on the existing repository** (branch and PRs instead of a fork or new repo) to reuse CI, docs, UI shell and conventions | High | ✅ plan, reuse ledger, ADR-0007 and the day-by-day fast path updated | 01 §5, 04, ADR-0007 |
| 36 | **Base workflows used mutable refs** (`trivy-action@master`, `gitleaks-action@v2`, unpinned checkout and setup actions) and had no permissions block | High | ✅ pinned by SHA (releases at least 14 days old), read-only permissions, no persisted token; major bumps of four actions need a first-run review | commit `ci(security)` |

## Questions that unlock the next improvements

1. Personal AWS account, or a university-provided lab? Any budget cap?
2. Submission and viva dates, and the marking rubric?
3. Do you have a domain, or should the plan assume CloudFront for HTTPS?
4. Team number and section (for the cover page)?
