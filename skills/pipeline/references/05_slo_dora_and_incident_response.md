# Delivery Metrics, SLO Arithmetic and Incident Response

## 1. DORA delivery metrics

DORA now defines five software-delivery metrics in two groups. The older elite/high/medium/low tiers were dropped in the 2025 report in favor of seven team archetypes ([RedMonk summary](https://redmonk.com/rstephens/2025/12/18/dora2025/), [Future Processing](https://www.future-processing.com/blog/dora-devops-metrics/)). This standard therefore reports the metrics and trends, not a tier.

| Group | Metric | Definition |
| :-- | :-- | :-- |
| Throughput | Deployment frequency | How often code reaches production |
| Throughput | Change lead time | Median time from first commit to running in production |
| Throughput | Failed deployment recovery time | Median time to restore service after a failed deployment |
| Instability | Change failure rate | Share of deployments needing rollback, hotfix or an incident response |
| Instability | Deployment rework rate | Share of deployments that are unplanned fixes for user-visible production issues |

Compute them with `scripts/dora_calc.py deployments.json` (input format in the script header) or from Apache DevLake or Four Keys. Rules of use: read throughput against instability together (fast with rising rework is not healthy); compare a team with its own past, never rank teams; if AI-assisted coding raises throughput, watch the instability pair.

## 2. SLO arithmetic

For a window $W$ (30 days = 720 h = 43,200 min) and target $S$:

$$\text{Error budget} = (1 - S)\,W \qquad \text{Burn rate} = \frac{\text{observed error ratio}}{1 - S} \qquad \text{Budget consumed} = \frac{\text{burn rate} \times \text{elapsed}}{W}$$

| SLO | Error budget | Full downtime in 30 days |
| :-: | :-: | :-: |
| 99.9% | 0.1% | 43.2 min |
| 99.95% | 0.05% | 21.6 min |
| 99.99% | 0.01% | 4.32 min |

`scripts/slo_calc.py --slo 99.9 --window-days 30 [--error-rate 0.0144 --elapsed-hours 1]` reproduces these and the alert table.

## 3. Multi-window, multi-burn-rate alerts

Fire only when **both** the long and the short window (long / 12) exceed the burn-rate threshold. Generate rules with `sloth generate -i slo.yml -o prometheus-slo-rules.yml` (template: `templates/slo.yml`). Verify the window pairs against your Sloth version's defaults.

| Severity | Burn rate | Long window | Short window | Budget consumed when firing | Target |
| :-- | :-: | :-: | :-: | :-: | :-- |
| Page (SEV1/SEV2) | 14.4 | 1 h | 5 min | 2% | On-call pager |
| Page (SEV2) | 6 | 6 h | 30 min | 5% | On-call pager |
| Ticket (SEV3) | 3 | 24 h | 2 h | 10% | Team backlog |
| Ticket (SEV3) | 1 | 72 h | 6 h | 10% | Team backlog |

Every alert carries a `runbook` label. Offer a 28-day window when the team prefers whole weeks. Add a latency SLI (for example $p_{95} < 300\,\text{ms}$ for 99% of requests) beside the availability SLI.

## 4. Incident severity and roles

| Severity | Definition | Response | Updates | Postmortem |
| :-: | :-- | :-- | :-: | :-: |
| SEV1 | Critical outage, data loss/corruption, or active breach | Page immediately; Incident Commander at once | every 30 min | required, within 5 business days |
| SEV2 | Major degradation of a critical function or large user segment | Page on-call; start within 15 min | hourly | required, within 5 business days |
| SEV3 | Minor degradation with a workaround | Ticket; business hours | at resolution | optional |
| SEV4 | Cosmetic or internal-only | Backlog | none | no |

Roles: **Incident Commander** (decision authority, sets severity, runs triage), **Operations Lead** (investigation and remediation), **Communications Lead** (status page, customers, stakeholders), **Scribe** (timestamped timeline). Postmortems are blameless: timeline, 5-Whys, action items with owners and due dates (`templates/POSTMORTEM.md`). A suspected breach also triggers the security and legal contacts defined in the team's response plan.
