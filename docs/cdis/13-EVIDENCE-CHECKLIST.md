# Evidence checklist

A free-plan AWS account can close after its term, and the stack is destroyed after every demo, so capture evidence as you go. Store files in `docs/evidence/` (screenshots, exports); name them with the item number.

| # | Evidence | When | Done |
| :-: | :-- | :-- | :-: |
| E1 | `tofu plan` summary and `tofu apply` output | each apply | [ ] |
| E2 | VPC resource map (subnets, route tables, endpoints) | after phase 2 | [ ] |
| E3 | Security group rules for `sg-alb` and `sg-app` | after phase 2 | [ ] |
| E4 | ALB target group with healthy targets in both AZs | after phase 2 | [ ] |
| E5 | ASG details and activity history | after phase 2 and after D1 and D3 | [ ] |
| E6 | Dashboard with the SIMULATED badge, tiles and charts | demo | [ ] |
| E7 | DynamoDB items: reading, `LATEST`, device (hash only), alert | after seeding | [ ] |
| E8 | CloudWatch dashboard before, during and after load | D3 | [ ] |
| E9 | Locust report (percentiles, error rate, users) | D3 | [ ] |
| E10 | Alarm emails: 5xx or ingest errors, silent ingest | D2 and D4 | [ ] |
| E11 | Composite and SLO burn-rate alarm states | D2 | [ ] |
| E12 | VPC Flow Logs: rejected internet traffic to the app tier | D7 | [ ] |
| E13 | PITR restore drill with RTO and RPO | D6 | [ ] |
| E14 | CI runs: `cloud-tests`, `gate`, `infra` green | each PR | [ ] |
| E15 | Coverage output (target 90% or more on core logic) | each PR | [ ] |
| E16 | Cost: calculator estimate, `infracost`, Billing after two days | weekly | [ ] |
| E17 | Teardown: empty Billing view, no NAT or ALB or instances | after each demo | [ ] |
| E18 | Screen recording of the scale-out and of the instance-loss drill | rehearsal | [ ] |

Each drill record has: date, operator, commands, observed result, screenshot, and any deviation from the expected result.
