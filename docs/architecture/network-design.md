# Network Architecture and Address Allocation

Region `ap-south-1`, two Availability Zones (`a`, `b`). Private ranges per RFC 1918.

## 1. VPC

`10.20.0.0/16` (65,536 addresses). Chosen to avoid `10.0.0.0/16` and `172.31.0.0/16` (AWS defaults) and common home/campus ranges, leaving room for peering.

## 2. Subnet plan

| Tier | AZ | Name | CIDR | Usable* | Route to internet | Hosts |
|---|---|---|---|---|---|---|
| Public | a | `pub-a` | `10.20.0.0/24` | 251 | IGW | ALB node, NAT GW |
| Public | b | `pub-b` | `10.20.1.0/24` | 251 | IGW | ALB node |
| Private app | a | `app-a` | `10.20.10.0/24` | 251 | NAT GW | EC2 (ASG) |
| Private app | b | `app-b` | `10.20.11.0/24` | 251 | NAT GW | EC2 (ASG) |
| Private data | a | `data-a` | `10.20.20.0/24` | 251 | none | Reserved: RDS/Postgres fallback, interface endpoints |
| Private data | b | `data-b` | `10.20.21.0/24` | 251 | none | same |
| Spare | — | — | `10.20.30.0/22`+ | — | — | Future (bastion-less admin, ECS) |

\*AWS reserves 5 addresses per subnet.

## 3. Route tables

| Table | Associated | Routes |
|---|---|---|
| `rt-public` | pub-a, pub-b | `10.20.0.0/16 local`, `0.0.0.0/0 → IGW` |
| `rt-app` | app-a, app-b | `10.20.0.0/16 local`, `0.0.0.0/0 → NAT`, `DynamoDB prefix list → gateway endpoint` |
| `rt-data` | data-a, data-b | `10.20.0.0/16 local` only |

Cost note: one NAT gateway (in `pub-a`) is cheapest but is a single-AZ dependency. Production would use one per AZ. Image pulls could use ECR interface endpoints instead of NAT; they also cost money, so the team documents the trade-off and chooses.

## 3b. NAT cost options (decide in Sprint 0)

A NAT gateway bills for every hour it exists plus data processed, and is a common source of surprise charges on student accounts. Options, cheapest first:

| Option | Cost | Trade-off |
|---|---|---|
| NAT gateway, created only while demoing, destroyed by `tofu destroy` | Moderate while up | Matches the abstract; needs discipline |
| NAT instance (FOSS NAT AMI such as fck-nat; verify licence and upkeep) | Low | You operate it; single point of failure |
| ECR + CloudWatch + SSM interface endpoints instead of NAT | Per endpoint per AZ per hour | More endpoints, no NAT |
| App instances in public subnets with no inbound except from `sg-alb` | Lowest | Weakens the "private app tier" story; document the compromise |

The submitted abstract mentions a NAT gateway; if the final choice differs, adjust the wording before the report.

## 3c. Network evidence

Enable **VPC Flow Logs** (to CloudWatch Logs, 14-day retention) on the VPC. It gives accepted/rejected traffic evidence for the "secure communication" section at low cost.

## 4. Security groups (stateful, reference-by-SG)

| SG | Inbound | Outbound |
|---|---|---|
| `sg-alb` | 80, 443 from `0.0.0.0/0` | TCP 80 to `sg-app` |
| `sg-app` | TCP 80 from `sg-alb` only | 443 to `0.0.0.0/0` (ECR, CloudWatch, SSM), DynamoDB via gateway endpoint |
| `sg-data` (fallback) | 5432 from `sg-app` | none |
| *(no SSH)* | Access via **SSM Session Manager**, no port 22, no key pairs | — |

## 5. Network ACLs

Default allow on public/app; `data` subnets deny all inbound except `10.20.10.0/23` (app tier) on 5432 and ephemeral return ports. NACLs are stateless, so return traffic ports 1024–65535 must be allowed.

## 6. Private connectivity

| Endpoint | Type | Purpose |
|---|---|---|
| DynamoDB | Gateway (free) | Readings traffic never leaves the AWS network |
| S3 | Gateway (free) | ECR layer storage, tofu state |
| CloudWatch Logs / SSM / ECR | Interface (optional) | Remove NAT dependency; costs per hour per AZ |

## 7. Secure data communication

| Hop | Protection |
|---|---|
| Browser/simulator → ALB | TLS 1.2+ (ACM certificate; HTTP redirects to HTTPS) |
| ALB → instance | Private subnet, SG-restricted (HTTP inside the VPC; can upgrade to TLS to nginx) |
| Instance → DynamoDB | IAM role (SigV4), gateway endpoint, endpoint policy limited to the three tables |
| At rest | DynamoDB and EBS encrypted with AWS-managed KMS keys |
| Device identity | Per-device API key, stored hashed; rotation per the [credential rotation section](../runbooks/cdis-operations.md) of the project runbook|
| Instances | IMDSv2 only, no public IP, no inbound SSH |

## 8. Address-allocation rationale (for the report)

- `/16` VPC, `/24` subnets: simple, readable octets (`0.x` public, `10.x` app, `20.x` data).
- Gaps between tiers leave room to add AZ `c` or more subnets without renumbering.
- Subnet size 251 hosts far exceeds the ASG max of 4 instances; the headroom supports ECS tasks or more nodes later.
