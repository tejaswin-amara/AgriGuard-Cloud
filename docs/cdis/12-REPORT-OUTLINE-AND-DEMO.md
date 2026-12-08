# Report outline, demo script and viva preparation

The marking rubric and dates were not provided. This outline follows the problem statement; when you get the rubric, re-order the sections and weight the evidence toward the heaviest criteria.

## Report outline (map each section to a requirement)

| # | Section | Content | Evidence |
| :-: | :-- | :-- | :-- |
| 1 | Abstract and problem | The submitted abstract, simulated-data statement | `CDIS_Project14_Abstract.docx` |
| 2 | Requirements | Table R1 to R10 from the [brief](00-PROJECT-BRIEF.md) with status | traceability matrix |
| 3 | Architecture | Diagram, components, request paths, why EC2 Auto Scaling (ADR-0005) | `aws-architecture.md` figure |
| 4 | Network design and address allocation | VPC `10.20.0.0/16`, six subnets, routes, security groups, NACL, endpoints, rationale | `network-design.md`, VPC resource map screenshot |
| 5 | Secure communication | TLS options (ADR-0009), SG chaining, IAM least privilege, no SSH, IMDSv2, key handling, STRIDE model | `threat-model-cdis.md`, Flow Logs screenshot |
| 6 | Data design | DynamoDB keys, access patterns, TTL, limits, why DynamoDB (ADR-0004) | `data-model.md`, items screenshot |
| 7 | Application | API, simulator, alert rules, dashboard | API contract, UI screenshots |
| 8 | Containerization and deployment | Images, ECR, bootstrap, OpenTofu, CI/CD with OIDC | runbook, workflow runs |
| 9 | Scaling and availability | Target tracking, instance loss drill D1, scale-out drill D3 | ASG activity history, graphs |
| 10 | Observability | Metrics, logs, alarms, SLOs, dashboard, drills D2, D4, D5 | CloudWatch screenshots, alarm emails |
| 11 | Testing and quality | Test counts, coverage, property tests, drift tests, gates | CI run, coverage output |
| 12 | Cost | Cost model, measured daily cost, teardown | [cost model](11-COST-MODEL.md) |
| 13 | Risks, limits and future work | Residual risks, honest limits, extensions | threat model, hardening roadmap |
| 14 | Conclusion | What was built, what was measured | none |

Be explicit about limits: simulated data only, heuristics not agronomy, no end-user login, single NAT dependency, per-instance rate limiting.

## 10-minute demo script

| Min | Action | Show |
| :-: | :-- | :-- |
| 0:00 | State the goal and the SIMULATED rule | Brief slide |
| 0:45 | Architecture and network in one diagram | Figure |
| 1:45 | `tofu` outputs, ALB target health, ASG with two instances in two AZs | AWS console |
| 3:00 | Start the simulator; tiles update on the dashboard | Browser |
| 4:00 | `--scenario heatwave`: alert appears; acknowledge it | Browser |
| 5:00 | CloudWatch dashboard: ingest rate, latency, CPU, instances | Console |
| 6:00 | Drill D1: terminate one instance; dashboard stays up, ASG replaces it | Console and browser |
| 7:30 | Drill D2: send an invalid reading; error metric and alarm | Console, email |
| 8:30 | Scale-out recording from the earlier Locust run | Graph |
| 9:15 | Cost and teardown (`tofu destroy`) | Cost table |

Rehearse twice. Record a backup video of the scale-out, because it takes minutes and live demos fail.

## Likely viva questions

| Question | Where to find the answer |
| :-- | :-- |
| Why DynamoDB and not PostgreSQL? | ADR-0004: write pattern, no operations, TTL, cost; trade-offs are fixed access patterns |
| How is the time series keyed and why per device per day? | `data-model.md`: bounded partitions, range queries by sort key |
| Why a private app tier and what does the NAT do? | `network-design.md`, ADR-0008 |
| How do devices authenticate? | Per-device key, hashed, constant-time compare; `api-contract.md` |
| What happens if DynamoDB is down? | 503 and metrics; `/health` stays 200 so targets are not drained; `/health/ready` reports it |
| What if two instances evaluate the same alert? | Deterministic id plus conditional put (ADR-0010) |
| How does Auto Scaling decide? | Target tracking on CPU 50% and requests per target; instance refresh for deploys |
| Why can the demo not scale organically? | About 5 writes per second; Locust drives the load |
| How do you know the system is healthy? | SLOs and burn-rate alarms in `slo.md`, dashboard |
| What are the security risks left? | Threat model residual table |
| Is the data real? | No. Every reading is simulated and labelled everywhere |
| What would you do next? | `hardening-roadmap.md` |
