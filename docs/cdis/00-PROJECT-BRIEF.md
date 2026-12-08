# CDIS Project 14 — Project Brief

**Course:** Cloud Infrastructure and Services (25CS2206E), A.Y. 2026-2027
**Project:** Cloud-Based Smart Agriculture and Crop Monitoring Platform
**Guide:** Divya Priya Degala, Assistant Professor, CS&IT
**Team:** Tejaswin Amara (2520090104) · Sai Ram Pragnay Murikipudi (2520090081) · Namish Aditya Vallala (2520090110)
**Process standard:** engineering pipeline v3.2.0 (`skills/pipeline/`), see [10-QUALITY-GATES](10-QUALITY-GATES.md).
**Base codebase:** `tejaswin-amara/AgriGuard-AI` (MIT) — extended, not rewritten. See [01-REUSE-AND-FOSS-PLAN](01-REUSE-AND-FOSS-PLAN.md).

## 1. Goal

A farmer-facing platform that ingests **simulated** sensor readings (soil moisture, temperature, humidity), stores history, and shows live and historical dashboards. The point of the course project is the **cloud infrastructure**: containerized app on EC2, Auto Scaling, load balancing, a designed network with address allocation, a time-series store, and CloudWatch observability.

## 2. Requirement traceability

| # | Problem-statement requirement | Delivered by | Doc |
|---|---|---|---|
| R1 | Collect simulated soil moisture, temperature, humidity | `simulator/` service posting to `/api/v1/ingest/readings` | [api contract](../api/api-contract.md) |
| R2 | Store historical observations | DynamoDB `agri_readings` (time-series key design) | [data model](../architecture/data-model.md) |
| R3 | Dashboards for farmers | React dashboard (latest tiles, trend charts, alerts) | [SRS](02-SRS.md) FR-5..FR-8 |
| R4 | Containerized | Docker images for backend + frontend, stored in ECR | [deployment runbook](06-DEPLOYMENT-RUNBOOK.md) |
| R5 | Deployed on EC2 with Auto Scaling | Launch Template + ASG (2 AZ, min 2 / max 4) | [aws architecture](../architecture/aws-architecture.md) |
| R6 | Load balancing | Application Load Balancer, health check `/api/v1/health` | same |
| R7 | Network architecture and address allocation | VPC `10.20.0.0/16`, 6 subnets, SGs, endpoints | [network design](../architecture/network-design.md) |
| R8 | Secure data communication | HTTPS at ALB, private subnets, SG chaining, IAM roles, per-device API keys | same |
| R9 | Appropriate database | DynamoDB (decision record ADR-0004) | [ADR-0004](../architecture/adr/0004-dynamodb-for-readings.md) |
| R10 | CloudWatch: app health, processing errors, infra utilization | Custom metrics (EMF), logs, alarms, dashboard | [observability](../architecture/observability.md) |

## 3. Scope

**In scope:** sensor simulator, ingestion API, readings store, alert rules, dashboard, AWS infrastructure as code, CloudWatch, CI/CD, load/failure testing, documentation.

**Out of scope (documented, not built):** real IoT hardware / AWS IoT Core, field-validated agronomy, mobile apps, user billing, multi-tenant admin.

**Kept from AgriGuard-AI but not required for grading:** weather providers (Open-Meteo) as an optional "real weather vs simulated field" comparison panel. The torch / XGBoost / ChromaDB advisory stack is **excluded from the deployed image** (see reuse plan).

## 4. Honesty rule (inherited from AGENTS.md)

All sensor data is simulated. Every reading carries `source: "simulated"` and the UI shows a provenance badge. Nothing is presented as a field observation.

## 5. Assumptions (confirm or change)

| ID | Assumption | Why |
|---|---|---|
| A1 | AWS region `ap-south-1` (Mumbai) | Lowest latency from Hyderabad |
| A2 | **Account type unconfirmed.** Personal account (new accounts since 15 Jul 2025 get $100–$200 credits; Free plan closes after 6 months or when credits run out) **or** a university-provided AWS Academy-style lab with restricted IAM | Drives cost and what OpenTofu may create (see [plan review](08-PLAN-REVIEW.md) §1) |
| A3 | Work stays on branch `cdis/cloud-platform` and is merged only after review; use a fork if the 1M1B submission on `main` must stay frozen | Keeps the internship submission intact |
| A4 | DynamoDB chosen (matches the submitted abstract) | PostgreSQL remains the local/test fallback |
| A5 | No domain assumed. HTTPS options: (a) CloudFront in front of the ALB for a default `*.cloudfront.net` certificate, (b) free subdomain + certificate imported into ACM, (c) HTTP demo with the gap documented | Device keys must not travel over plain HTTP in the demo |
| A6 | Team number and section still to be supplied | Not in the brief |
| A7 | Simulator runs outside the ASG (laptop or one small separate instance) so ingestion is a real external client | Clear client/server boundary for the report |
| A8 | Walking skeleton (container behind ALB + ASG) is deployed in week 1 | Infra risk is retired first |
