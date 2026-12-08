# STRIDE threat model: Project 14 cloud platform

- **Scope:** ingestion API, dashboard, AWS network and compute, CI/CD to AWS. Complements the base repo's `threat-model.md`, which covers the original advisory app.
- **Date / reviewer:** 2026-11-25 / draft by the team; to be reviewed by the guide
- **Data classification:** public / internal. Sensor data is simulated; device API keys and AWS credentials are the only secrets. No PII is collected. The free-plan AWS terms say not to process sensitive data on such accounts; this project does not.

## Trust boundaries and flows

```mermaid
flowchart LR
  B[Browser] -->|HTTPS| E[Edge: CloudFront or ALB]
  S[Simulator / device] -->|HTTPS + X-Device-Key| E
  E -->|HTTP, SG-restricted| A[App instance: nginx + FastAPI]
  A -->|SigV4, gateway endpoint| D[(DynamoDB)]
  A -->|logs, EMF| C[CloudWatch]
  G[GitHub Actions] -->|OIDC role| W[AWS account]
  O[Operator] -->|SSM Session Manager| A
  R[ECR images] --> A
```

| Boundary | Inputs crossing it | Assets reachable |
| :-- | :-- | :-- |
| Internet → edge | Dashboard requests, ingest JSON bodies, headers incl. `X-Device-Key` | ALB, API surface |
| Edge → app tier | Forwarded requests | App instances, IAM instance role |
| App → DynamoDB | Reads and writes by the instance role | Readings, farms, alerts |
| CI → AWS | OIDC token, image pushes, `tofu plan/apply` | ECR, account resources |
| Operator → instance | SSM session | Shell on instance |
| Supply chain → image | Base images, packages, Actions | Everything the image can do |

## Threats

| ID | STRIDE | Attack vector | Impact | Mitigation (tool or control) | Status |
| :-: | :-- | :-- | :-: | :-- | :-: |
| S1 | Spoofing | Fake device posts readings with a guessed or stolen key | High | Per-device keys (256-bit random) stored only as SHA-256 hashes, constant-time compare, identical 401 for unknown device, wrong key and missing key, per-device rate limit, rotation runbook. Implemented and tested | mitigated in code |
| S2 | Spoofing | Stolen CI credentials used against AWS | Critical | GitHub OIDC role, no long-lived keys, role limited to ECR push + plan; apply needs environment approval | open |
| T1 | Tampering | Out-of-range or malformed readings poison dashboards and alerts | High | Range validation, timestamp window (5 min future, 7 days past), `quality: suspect` flag, `ValidationRejects` metric, unknown fields rejected. Implemented and tested incl. property tests | mitigated in code |
| T2 | Tampering | Plaintext HTTP lets keys or data be altered in transit | High | HTTPS at the edge (ADR-0009), HTTP redirect, SG chaining | open |
| T3 | Tampering | Image or dependency compromise | Critical | Adoption gate, 14-day cooldown, SHA-pinned Actions, hashed lockfiles, ECR scan on push, Trivy SHA-pinned, Gitleaks | open |
| R1 | Repudiation | No record of who changed infrastructure or acknowledged alerts | Medium | PR-reviewed OpenTofu, CloudTrail (account default event history), alert `acknowledged_by` field, request ids in logs | open |
| I1 | Info disclosure | Device keys or AWS secrets in logs, git or the plan artifact | High | No key logging, Gitleaks pre-commit and CI, SSM Parameter Store SecureString, review `tfplan` artifact retention | open |
| I2 | Info disclosure | Public DynamoDB or S3 exposure | High | No public policies, gateway endpoint policy limited to three tables, Checkov scan | open |
| I3 | Info disclosure | Internet reaches app instances directly | High | Private subnets, no public IP, `sg-app` allows 80 only from `sg-alb`, VPC Flow Logs | open |
| D1 | Denial of service | Flood of ingest requests exhausts instances or DynamoDB | High | ALB + ASG scale-out, body limit 64 KB, batch limit 100, per-device in-process rate limit (per instance), DynamoDB on-demand, alarms. WAF is future work | partly mitigated |
| D2 | Denial of service | Runaway cost (forgotten NAT, scale to max) | High | Budget alarm at 80%, ASG max 4, teardown runbook, Infracost in PRs | open |
| D3 | Denial of service | Single AZ failure | Medium | Two AZs, ASG across both, ELB health checks, drill D1 | open |
| E1 | Elevation | Over-broad instance role lets a compromised app touch the account | Critical | Least-privilege role: three tables and their indexes, ECR pull for two repositories, logs under `/agri/*`, `PutMetricData` limited to the `CWAgent` namespace, one SSM parameter; IMDSv2 only. Written in `iam.tf`, not yet applied | written |
| E2 | Elevation | Operator access via SSH keys | Medium | No port 22, no key pairs, SSM Session Manager with logging | open |

## Agent-specific threats

An AI coding agent works on this repo. Cross-check PI-01 to PI-15 in `skills/pipeline/references/06_adoption_gate_and_license_matrix.md`: run `python skills/pipeline/scripts/verify_agent_safety.py --scan .` in CI and install the guard hook (`pipeline.py hooks`). Treat `AGENTS.md`, `CLAUDE.md`, skills and any `.mcp.json` as an attack surface and review changes to them like code. `tofu apply` and `tofu destroy` are Tier 5 and human-only.

## Residual risk

| Risk | Acceptance criteria | Owner | Review by |
| :-- | :-- | :-- | :-: |
| ALB-to-instance hop is HTTP inside the VPC | Accepted for the demo; SG-restricted; TLS to nginx listed as future work | Infra lead | Sprint 5 |
| No end-user authentication on the dashboard | Accepted: simulated data only, read-only; Cognito/OIDC listed as future work | Backend lead | Report |
| Single NAT gateway or instance is a single-AZ dependency | Accepted for cost; affects pulls and telemetry, not serving | Infra lead | Sprint 3 |
| Free-plan AWS account closes after its term | Export evidence and screenshots before the term ends | Whole team | Before submission |

## Additional residual risks found while building

| Risk | Acceptance criteria | Owner | Review by |
| :-- | :-- | :-- | :-: |
| A revoked or rotated device key can still work for up to 60 s on an instance that cached it (a new key works at once) | Accepted: window equals `DEVICE_CACHE_SECONDS`; set it to 0 for immediate revocation at the cost of one read per request | Backend lead | Sprint 5 |
| One shared admin token protects farm and device registration and `/internal/check-offline` | Accepted for the demo; fails closed when unset; replace with Cognito or OIDC | Backend lead | Report |
| The CI apply role has PowerUserAccess plus IAM limited to `agri-*` names, usable only after a two-person environment approval | Accepted; review the policy before first use; destroy `infra/bootstrap` after the course | Infra lead | Before first apply |
| The `tfplan` artifact may contain resource attributes | Keep artifact retention short (a few days) and the repository private | Infra lead | Sprint 3 |
| Container base images are not pinned by digest yet | Renovate `pinDigests` opens the PRs; pin before the final demo | Infra lead | Sprint 5 |
