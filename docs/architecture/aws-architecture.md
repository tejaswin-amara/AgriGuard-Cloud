# AWS Architecture

```mermaid
flowchart TB
  user([Farmer browser]) -->|HTTPS 443| alb
  sim([Sensor simulator]) -->|HTTPS + device key| alb
  subgraph VPC["VPC 10.20.0.0/16 (ap-south-1)"]
    subgraph pub["Public subnets (2 AZ)"]
      alb[Application Load Balancer]
      nat[NAT Gateway]
    end
    subgraph app["Private app subnets (2 AZ)"]
      asg[["Auto Scaling Group<br/>EC2 AL2023 + Docker<br/>nginx -> FastAPI"]]
    end
    vpce[(Gateway endpoint: DynamoDB, S3)]
    asg --> vpce
    asg --> nat
  end
  vpce --> ddb[(DynamoDB<br/>farms / readings / alerts)]
  nat --> ecr[ECR / public internet]
  asg -.metrics, logs.-> cw[CloudWatch<br/>Logs, Metrics, Alarms, Dashboard]
  cw --> sns[SNS email]
  alb -.5xx, latency, healthy hosts.-> cw
```

## Components

| Layer | Service | Configuration |
|---|---|---|
| Edge | Application Load Balancer | Listener 80 (redirect) and 443 (ACM cert if a domain exists); target group port 80; health check `GET /api/v1/health` (liveness: 200 while the process serves, never dependent on DynamoDB, so a shared storage outage cannot drain every target), interval 15 s, healthy 2 / unhealthy 3 |
| Compute | EC2 Launch Template | Amazon Linux 2023, `t3.small`, IAM instance profile, IMDSv2 required, EBS gp3 encrypted, user-data installs Docker + CloudWatch agent and runs the images |
| Scaling | Auto Scaling Group | 2 AZs, min 2 / desired 2 / max 4, health check type ELB, grace 120 s; target tracking: average CPU 50% and ALB requests per target |
| Container registry | ECR | Backend and frontend repos, scan on push, lifecycle keeps last 10 tags |
| Data | DynamoDB on-demand | Three tables, point-in-time recovery on, TTL on readings |
| Config/secrets | SSM Parameter Store (SecureString) | Device key salt, alert email; read by instance role |
| Observability | CloudWatch | See [observability](observability.md) |
| Notifications | SNS topic | Email subscription for alarms |
| IaC | OpenTofu | `infra/tofu/`, remote state in S3 + DynamoDB lock (or local for the demo) |

## Request paths

1. **Dashboard:** browser → ALB → instance nginx (static React + `/api` proxy) → FastAPI → DynamoDB (via gateway endpoint).
2. **Ingestion:** simulator → ALB → nginx → FastAPI `/ingest/readings` → validate → `PutItem` readings + update `LATEST` → emit EMF metric → alert evaluation.
3. **Scale event:** CPU alarm → ASG launches instance from the template → pulls images from ECR → registers with the target group after passing health checks.

## Design notes

- **Two containers per instance** (nginx+React, FastAPI) via compose. Simple, and the ASG scales whole instances. ECS/Fargate is a documented alternative ([ADR-0005](adr/0005-ec2-asg-over-ecs.md)).
- **Stateless backend** — no local state, so any instance can be terminated safely.
- **Failure behaviour:** DynamoDB errors return 503 and count in `ProcessingErrors`; the simulator retries with backoff.

## Implementation status (this pack)

| Element | File | State |
| :-- | :-- | :-- |
| VPC, subnets, routes, endpoints, NACL, flow logs | `infra/tofu/network.tf` | Written; `tofu fmt` clean; **not applied** |
| Security groups, ALB, ASG, launch template, scaling policies | `security.tf`, `compute.tf` | Written; **not applied** |
| Tables, ECR, IAM | `data.tf`, `ecr.tf`, `iam.tf` | Written; table names guarded by a test |
| Alarms, SLO burn rates, dashboard, budget | `observability.tf` | Written; **not applied** |
| Optional CloudFront (HTTPS without a domain) | `cloudfront.tf` | Written, off by default |
| Instance bootstrap and CloudWatch agent | `infra/user-data/` | Written |
| CI roles | `infra/bootstrap/main.tf` | Written; human-run once |

`tofu validate` could not run where this pack was built (the provider registry was unreachable), so the first `tofu init && tofu validate` is the first real check. Expect small attribute fixes.

