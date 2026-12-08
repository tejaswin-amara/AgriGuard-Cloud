# Adoption gate record (pipeline standard, `references/06`)

Every new package, Action, image or tool passes the gate before it enters the repo. This file records what was done for the FOSS shortlist and what is still open.

## Status

| Check | Result |
| :-- | :-- |
| 0 Reuse ladder | Done: [reuse plan](01-REUSE-AND-FOSS-PLAN.md) lists existing code first |
| 3 Licence fit | Expected verdicts below, from the licences each project publishes (to the best of our knowledge); **unverified** until step 1/2 runs |
| 6 Release-age cooldown | **Done** for pins below: versions are the newest releases at least 14 days old on 2026-11-25, read from the PyPI and npm registries and from git tag commit dates |
| 8 Pinned | Actions pinned by SHA in `.github/workflows/`; Python and npm direct dependencies pinned exactly; lockfiles with hashes still to generate |
| 1, 2, 4, 5, 7 Archived, maintenance, Scorecard, provenance, ownership | **Not run.** The script could not reach the GitHub API without a `GITHUB_TOKEN` (HTTP 403 rate limit) |

Run once, with a token, from the repo root:

```bash
export GITHUB_TOKEN=<fine-grained read-only token>
python skills/pipeline/scripts/check_dependency.py --file docs/cdis/adoption-repos.txt --mode hosted
python skills/pipeline/scripts/check_dependency.py bridgecrewio/checkov terraform-linters/tflint opentofu/opentofu --mode dev-tool --security-tool
```

Paste the output below this line and mark any REVIEW or DENY for a human decision.

## Shortlist, use mode and expected licence verdict

Runtime libraries are `hosted` (we run them inside our own service; becomes `distributed` if the image is ever published). CLI tools are `dev-tool`.

| Tool | Slug | Mode | Licence (expected) | Expected verdict |
| :-- | :-- | :-: | :-- | :-: |
| OpenTofu | opentofu/opentofu | dev-tool | MPL-2.0 | ALLOW |
| terraform-aws-modules (alb, autoscaling, security-group, dynamodb-table, cloudwatch) | terraform-aws-modules/terraform-aws-* | dev-tool | Apache-2.0 | ALLOW |
| boto3 | boto/boto3 | hosted | Apache-2.0 | ALLOW |
| moto | getmoto/moto | dev-tool | Apache-2.0 | ALLOW |
| Schemathesis | schemathesis/schemathesis | dev-tool | MIT | ALLOW |
| Locust | locustio/locust | dev-tool | MIT | ALLOW |
| Recharts | recharts/recharts | hosted | MIT | ALLOW |
| TanStack Query | TanStack/query | hosted | MIT | ALLOW |
| date-fns | date-fns/date-fns | hosted | MIT | ALLOW |
| openapi-typescript | openapi-ts/openapi-typescript | dev-tool | MIT | ALLOW |
| shadcn/ui (copied code) | shadcn-ui/ui | hosted | MIT | ALLOW |
| Vitest | vitest-dev/vitest | dev-tool | MIT | ALLOW |
| Checkov | bridgecrewio/checkov | dev-tool | Apache-2.0 | ALLOW |
| tflint | terraform-linters/tflint | dev-tool | MPL-2.0 | ALLOW |
| amazon-cloudwatch-agent | aws/amazon-cloudwatch-agent | hosted | Apache-2.0 | ALLOW |
| hadolint | hadolint/hadolint | dev-tool | GPL-3.0 | ALLOW (dev-tool only; never ship it) |
| Grafana OSS (optional) | grafana/grafana | hosted | AGPL-3.0 | **REVIEW**; keep it out of the deployed stack |
| Terraform (not used) | hashicorp/terraform | any | BUSL-1.1 | DENY for hosted |
| LocalStack (not used) | localstack/localstack | dev-tool | proprietary since March 2026 | **REVIEW**; the bundle's own tool catalogue still lists it, so treat that row as stale |

## Pins resolved on 2026-11-25 (14-day cooldown applied)

| Ecosystem | Pins |
| :-- | :-- |
| PyPI (`backend/requirements-*.txt`) | fastapi 0.163.1 · uvicorn 0.54.0 · pydantic 2.14.3 · pydantic-settings 2.16.3 · boto3 1.44.0 · httpx 0.28.1 · pytest 9.2.0 · pytest-cov 7.1.0 · hypothesis 6.170.15 · moto 5.2.5 · schemathesis 4.33.2 · locust 2.47.0 · ruff 0.17.4 |
| npm (`docs/cdis/frontend-deps.txt`, already applied on this branch) | recharts 3.10.1 · @tanstack/react-query 5.107.1 · date-fns 4.4.0 · react-is 19.3.1 · vitest 5.1.0 · @testing-library/react 16.3.3 · @testing-library/dom 10.4.2 · jsdom 31.0.0 · tailwindcss 3.4.19 (held back from v4) |
| GitHub Actions (SHA-pinned) | checkout v7.0.1 · setup-python v7.1.0 · upload-artifact v7.0.2 · download-artifact v8.0.2 · harden-runner v2.22.4 · configure-aws-credentials v6.3.0 · amazon-ecr-login v2.1.7 · setup-opentofu v2.0.2 · setup-tflint v6.3.2 · docker/setup-buildx-action v4.4.1 · docker/build-push-action v7.4.0 |

Action dates are git commit dates of the tagged commit, not release-publication dates; Renovate's `minimumReleaseAge` enforces the cooldown from here on. `actions/setup-node` v7.1.0 (SHA `949feb2413d6458794dcd2491c4babbbce0c15c1`) is resolved for the frontend job if you add one.

## Incident watchlist note

The bundle's watchlist records a March 2026 compromise of a widely trusted scanner (Trivy) through mutable tags. This project therefore pins every Action by SHA, runs Trivy only from a SHA-pinned Action or a verified binary, and does not use `@latest` anywhere.


The four runtime libraries removed from the plan (aws-embedded-metrics, structlog, tenacity, slowapi) were replaced by tested stdlib code (ADR-0010), so they no longer need the gate. `terraform-aws-modules` was not used (ADR-0006). All versions above were exercised: backend and simulator tests ran against exactly these pins in a clean install, and the frontend lint, tests and production build ran with the npm pins.