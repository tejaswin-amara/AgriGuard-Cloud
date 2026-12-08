# CloudWatch Observability

Three questions the dashboard must answer: **Is the app healthy? Are readings failing to process? Is the infrastructure saturated?**

## 1. Signals

| Area | Signal | Source | Namespace / log group |
|---|---|---|---|
| App health | ALB `HealthyHostCount`, `UnHealthyHostCount`, `HTTPCode_Target_5XX_Count`, `TargetResponseTime` (p95) | ALB | `AWS/ApplicationELB` |
| App health | `/api/v1/health` status, dependency checks | FastAPI | custom `AgriMonitor/App` → `HealthCheckFailures` |
| Processing | `ReadingsIngested`, `ProcessingErrors`, `ValidationRejects`, `DynamoDBWriteFailures`, `IngestLatencyMs` | Backend via **Embedded Metric Format** JSON logs | `AgriMonitor/Ingest` |
| Processing | Structured error logs with `error_code`, `device_id`, `trace_id` | Backend | `/agri/backend` |
| Infra | EC2 `CPUUtilization`, `NetworkIn/Out`, `StatusCheckFailed` | EC2 | `AWS/EC2` |
| Infra | Memory, disk used % | CloudWatch agent | `CWAgent` |
| Scaling | `GroupInServiceInstances`, `GroupDesiredCapacity` | ASG | `AWS/AutoScaling` |
| Data tier | `ThrottledRequests`, `SystemErrors`, consumed capacity | DynamoDB | `AWS/DynamoDB` |
| Cost | Budget alarm | AWS Budgets | — |

## 2. Logging

JSON lines to stdout; the Docker `awslogs` driver (or the CloudWatch agent) ships them to `/agri/backend`, `/agri/nginx`. Fields: `ts level msg request_id device_id farm_id error_code latency_ms`. Retention 14 days. Never log API keys.

EMF example emitted per ingest batch:

```json
{"_aws":{"Timestamp":1764579000000,"CloudWatchMetrics":[{"Namespace":"AgriMonitor/Ingest",
 "Dimensions":[["Service"]],"Metrics":[{"Name":"ReadingsIngested","Unit":"Count"},
 {"Name":"ProcessingErrors","Unit":"Count"},{"Name":"IngestLatencyMs","Unit":"Milliseconds"}]}]},
 "Service":"backend","ReadingsIngested":12,"ProcessingErrors":0,"IngestLatencyMs":41}
```

## 3. Alarms (all notify the SNS email topic)

| Alarm | Condition | Meaning |
|---|---|---|
| `alb-5xx-high` | 5XX > 5 in 5 min | App errors |
| `alb-unhealthy-hosts` | `UnHealthyHostCount` ≥ 1 for 3 min | Instance failing checks |
| `alb-latency-p95` | p95 > 1 s for 5 min | Slow responses |
| `ingest-errors` | `ProcessingErrors` > 10 in 5 min | Readings failing |
| `ingest-silent` | `ReadingsIngested` = 0 for 10 min (treat missing as breaching) | Simulator/pipeline stopped |
| `cpu-high` | ASG average CPU > 70% for 10 min | Scaling not keeping up |
| `ddb-throttles` | `ThrottledRequests` > 0 | Capacity issue |
| `budget-80pct` | 80% of monthly budget | Cost control |

## 4. Dashboard `agri-monitor-overview`

Row 1 App health: healthy hosts, 5xx, p95 latency. Row 2 Processing: ingested vs errors, ingest latency. Row 3 Infrastructure: CPU, memory, instance count, network. Row 4 Data: DynamoDB consumed capacity, throttles. Row 5: Logs Insights widget of the last 20 errors.

Logs Insights starter query:

```
fields @timestamp, level, error_code, device_id, msg
| filter level = "ERROR"
| sort @timestamp desc
| limit 20
```

## 5. Scaling policies tie-in

Target tracking on average CPU 50% and ALB `RequestCountPerTarget`. Alarms above are for humans; the scaling policy alarms are created by the ASG.

## 5b. Runbook link per alarm

Each alarm description contains a runbook path: 5xx → `docs/runbooks/incident-response.md`, unhealthy hosts → `rollback.md`, ingest errors → `dependency-outage.md`, DynamoDB issues → `dynamodb-restore.md` (new in this pack; `database-restore.md` already exists for the PostgreSQL path). The first four runbooks come from the base repo; add a Project 14 section to each in Sprint 4. Add one **composite alarm** (`platform-degraded`) that fires when unhealthy hosts and 5xx are both active, so the email is one signal instead of three.

## 6. Drills (evidence for the report)

| Drill | Action | Expected |
|---|---|---|
| D1 | Terminate one instance | `UnHealthyHostCount` blips, ASG replaces, no user-visible outage |
| D2 | Send invalid payloads | `ValidationRejects` and `ProcessingErrors` rise, alarm fires |
| D3 | Locust ramp | CPU rises, instance count 2 → 4, latency recovers |
| D4 | Stop simulator | `ingest-silent` alarm fires |
| D5 | Deny DynamoDB in the IAM role | 503s, `DynamoDBWriteFailures`, alarm |
| D6 | Restore a table from point-in-time recovery into a new table | Data present at the chosen timestamp, documented steps |
| D7 | Review VPC Flow Logs for rejected traffic from the internet to the app tier | Rejected, as designed |

## Implemented as code (`infra/tofu/observability.tf`, `backend/app/cloud/observability.py`)

| Signal or alarm | Name or metric | Notes |
| :-- | :-- | :-- |
| EMF metrics (namespace `AgriMonitor/Ingest`, dimension `Service=backend`) | `ReadingsIngested`, `ValidationRejects`, `ProcessingErrors`, `DynamoDBWriteFailures`, `AlertsCreated`, `IngestLatencyMs` | One JSON line per request, no `PutMetricData` calls |
| Logs | `/agri/backend`, `/agri/nginx`, `/agri/vpc-flow` | JSON with `request_id`; 14-day retention |
| Alarms to the page topic | `agri-alb-5xx-high`, `agri-alb-unhealthy-hosts`, `agri-ingest-errors`, `agri-ddb-write-throttles`, composite `agri-platform-degraded` | `display_name` of the topic reads `[PAGE] agri` |
| Alarms to the ticket topic | `agri-alb-latency-p95`, `agri-ingest-silent`, `agri-cpu-high` | `[TICKET] agri` |
| SLO burn rates | `agri-slo-avail-page-14x`, `page-6x`, `tick-3x`, each a pair of window alarms joined by a composite | See [slo.md](slo.md) |
| Dashboard | `agri-monitor-overview` | Hosts, 5xx and requests, p95, ingest versus errors, ingest latency, CPU and memory, instances, DynamoDB, last 20 errors |
| Cost | AWS Budgets at 80% actual and 100% forecast | `monthly_budget_usd` |

Corrections made while building: the ALB health check is liveness only (a shared DynamoDB outage must not drain every target), and `/health/ready` is the dependency-aware endpoint for monitoring. Nothing here has run in AWS yet.
