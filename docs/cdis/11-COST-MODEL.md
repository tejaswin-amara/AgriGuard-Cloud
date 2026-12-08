# Cost model

No prices are quoted here: AWS prices and free-tier terms change, and a wrong number in a report is worse than an empty cell. This page gives the structure, the formula and the commands that produce the numbers from live sources. Fill the right-hand columns from the AWS Pricing Calculator for `ap-south-1` and from `infracost breakdown --path infra/tofu` (run it in CI on every infrastructure PR).

## Formula

$$C_{\text{month}} = \sum_{i \in \text{resources}} \left( r_i \cdot h_i + u_i \cdot p_i \right)$$

where $r_i$ is the hourly rate of resource $i$, $h_i$ the hours it exists in the month, $u_i$ the usage (GB, requests, LCUs, write units) and $p_i$ the unit price. For a course project the dominant terms are the always-on hourly resources, so the single biggest lever is $h_i$: destroy the stack after every demo day.

## Resource table

| Resource | Billing dimension | Quantity in this design | Hours or usage per month | Price source | Cost |
| :-- | :-- | :-: | :-: | :-- | :-: |
| EC2 `t3.small` (ASG) | per instance-hour | 2 (up to 4) | fill | Pricing Calculator | fill |
| EBS gp3 20 GB | per GB-month | 2 | fill | Pricing Calculator | fill |
| Application Load Balancer | per hour plus LCU | 1 | fill | Pricing Calculator | fill |
| NAT gateway | per hour plus per GB processed | 1 (ADR-0008) | fill | Pricing Calculator | fill |
| Public IPv4 addresses (ALB nodes, NAT) | per address-hour | about 3 | fill | Pricing Calculator | fill |
| DynamoDB on-demand | per million write and read request units, storage | 3 tables | about 5 writes/s at peak | Pricing Calculator | fill |
| ECR | per GB-month stored | 2 repositories | fill | Pricing Calculator | fill |
| CloudWatch | custom metrics, log ingestion and storage, alarms, dashboard | about 10 alarms, 1 dashboard | fill | Pricing Calculator | fill |
| VPC Flow Logs | log ingestion | 1 | fill | Pricing Calculator | fill |
| CloudFront (optional) | per request and GB out | 0 or 1 | fill | Pricing Calculator | fill |
| Data transfer out | per GB | small | fill | Pricing Calculator | fill |

Always-on baseline for a 24 h demo day is the sum of the hourly rows; a 30-day month is about 30 times that. Compare both numbers in the report.

## Decisions this table drives

| Decision | Rule |
| :-- | :-- |
| NAT gateway versus NAT instance versus endpoints (ADR-0008) | Pick the cheapest option whose monthly figure fits the budget alarm, and state the trade-off |
| `asg_min` and instance size | Keep 2 and `t3.small` unless the load test shows throttling |
| Log retention | 14 days; raise only for evidence you must keep |
| CloudFront | Enable only if HTTPS is required and no domain exists (ADR-0009) |

## Guard rails

| Control | Where |
| :-- | :-- |
| Budget with 80% actual and 100% forecast alerts | `infra/tofu/observability.tf` (`monthly_budget_usd`) |
| ASG maximum of 4 | `variables.tf` |
| Teardown after each demo | [deployment runbook](06-DEPLOYMENT-RUNBOOK.md) §5 |
| Cost estimate on every infrastructure PR | `infracost` (advisory gate) |
| Daily look at Billing during the project | calendar reminder |

## Evidence for the report

A screenshot of the Pricing Calculator estimate, the `infracost` output, and the Billing console after a two-day run. Record the measured daily cost and extrapolate it with the formula above.
