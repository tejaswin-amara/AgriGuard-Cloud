# Service level objectives

Computed with `python skills/pipeline/scripts/slo_calc.py --slo 99.5`. Measurements come from CloudWatch (ALB metrics and the EMF metrics in [observability](observability.md)). The pipeline's `templates/slo.yml` targets Prometheus and sloth; it applies to the optional local Prometheus profile, not to the graded CloudWatch setup.

## Objectives

| SLO | Objective | Window | SLI (good events / valid events) |
| :-- | :-: | :-: | :-- |
| Availability | 99.5% | 30 days | ALB requests not returning 5xx |
| Ingest success | 99% | 30 days | `ReadingsIngested` / (`ReadingsIngested` + `ProcessingErrors`), excluding client-side validation rejects |
| Latency | 95% under 300 ms | 30 days | ALB `TargetResponseTime` per request on `POST /ingest/readings` |

## Error budget

$$\text{budget} = (1 - 0.995) \times 30 \times 24\ \text{h} = 3.6\ \text{h of full downtime per 30 days}$$

$$\text{burn rate} = \frac{\text{observed error ratio}}{1 - \text{SLO}}$$

## Burn-rate alerts (availability, from `slo_calc.py`)

| Severity | Burn | Long window | Short window | Budget consumed at fire | Error ratio above |
| :-- | :-: | :-: | :-: | :-: | :-: |
| page | 14.4 | 1 h | 5 min | 2% | 0.072 |
| page | 6 | 6 h | 30 min | 5% | 0.03 |
| ticket | 3 | 24 h | 120 min | 10% | 0.015 |
| ticket | 1 | 72 h | 360 min | 10% | 0.005 |

## CloudWatch implementation

- Metric math expression `m_5xx / m_requests` over `HTTPCode_Target_5XX_Count` and `RequestCount`.
- Two alarms per row (long and short window); a **composite alarm** fires only when both are in ALARM, which gives the multi-window behaviour.
- Page-severity composites notify the SNS topic with subject prefix `[PAGE]`; ticket severity uses `[TICKET]`. There is no pager in this project, so "page" means email now.
- Every alarm's description holds its runbook path ([observability](observability.md) §5b). A missing runbook label fails review.
- Report the measured SLI over the load-test window and state whether the budget held.

## Implementation notes and limits

- Implemented in `infra/tofu/observability.tf` as `aws_cloudwatch_metric_alarm.slo_burn` (one per window) and `aws_cloudwatch_composite_alarm.slo_burn` (one per row). The ratio uses metric math `IF(req > 0, errs / req, 0)` so idle periods do not divide by zero.
- The 72 h ticket row of the table is **not implemented**: a CloudWatch alarm period cannot exceed one day, so a 3-day window would need a different mechanism. The 24 h ticket row is kept.
- The ingest-success and latency SLOs are defined but have no burn-rate alarms yet; they are reported from the dashboard over the load-test window.
- Page and ticket severities both notify by email today; there is no pager.
