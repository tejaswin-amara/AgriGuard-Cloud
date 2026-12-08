# ADR-0008: Egress path for private app instances

- **Status:** Proposed (decision pending AWS account type and budget)
- **Date:** 2026-11-25
- **Deciders:** Tejaswin Amara, Sai Ram Pragnay Murikipudi, Namish Aditya Vallala (review: Divya Priya Degala)
- **Supersedes:** none

## Context

App instances sit in private subnets and must reach ECR, CloudWatch and SSM. The submitted abstract mentions a NAT gateway. NAT gateways bill per hour plus data, a common source of surprise charges on new accounts.

## Decision drivers (with measurements)

| Driver | Target / measured value |
| :-- | :-- |
| Monthly cost of the egress path | Estimated with Infracost in Sprint 0; must fit the budget alarm |
| Security | No public IP on app instances |
| Availability | Survive loss of one AZ for serving traffic (egress needed only for pulls and telemetry) |
| Consistency with abstract | NAT wording kept or abstract edited |

## Considered options

| Option | Pros | Cons | Reversal cost |
| :-- | :-- | :-- | :-- |
| Do nothing (no egress) | Cheapest | Instances cannot pull images or send logs | n/a |
| A: NAT gateway, created only for demos | Matches the abstract; managed | Hourly cost while up | Low |
| B: NAT instance (FOSS NAT AMI such as fck-nat; verify licence and upkeep) | Cheaper | You operate it; single point of failure | Low |
| C: Interface endpoints (ECR, Logs, SSM) | No internet path at all | Per-endpoint per-AZ hourly cost | Medium |

## Decision outcome

Pending. Default recommendation: **A** with teardown discipline, switching to B if the Infracost estimate exceeds the budget.

## Consequences

- Positive: explicit cost decision before any apply.
- Negative / debt created: network doc and abstract may need a wording change.
- Follow-ups: choose in Sprint 0 (owner: infra lead).

## Reversal plan

Change route table targets and the module inputs; `tofu apply`. Under an hour.

## Verification

Instance can pull from ECR and ship logs; Billing view shows the expected daily cost after 48 hours.
