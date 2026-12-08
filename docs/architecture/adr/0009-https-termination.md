# ADR-0009: HTTPS termination without a domain

- **Status:** Proposed (decision pending domain availability)
- **Date:** 2026-11-25
- **Deciders:** Tejaswin Amara, Sai Ram Pragnay Murikipudi, Namish Aditya Vallala (review: Divya Priya Degala)
- **Supersedes:** none

## Context

ALB HTTPS needs an ACM certificate, which normally needs a domain. Device API keys must not travel over plain HTTP outside local testing.

## Decision drivers (with measurements)

| Driver | Target / measured value |
| :-- | :-- |
| Confidentiality of device keys | TLS 1.2+ on every public hop used in the demo |
| Cost and setup time | Under half a day, no paid domain |
| Evidence for the report | Browser shows a valid certificate |

## Considered options

| Option | Pros | Cons | Reversal cost |
| :-- | :-- | :-- | :-- |
| Do nothing (HTTP only) | Simplest | Keys exposed in transit | n/a |
| A: CloudFront in front of the ALB (default `*.cloudfront.net` certificate) | No domain needed | Extra service; origin hop stays HTTP unless restricted | Low |
| B: Free subdomain plus certificate imported into ACM | ALB-native TLS | Manual renewal | Low |
| C: Paid or institutional domain plus ACM | Cleanest | Cost, approvals | Low |

## Decision outcome

Pending. Default recommendation: **A**, restricting the ALB security group to the CloudFront origin-facing prefix list. Verify account eligibility and cost first.

## Consequences

- Positive: encrypted client traffic with no domain.
- Negative / debt created: origin hop is HTTP inside AWS; documented residual risk.
- Follow-ups: confirm with the guide whether HTTP demo is acceptable.

## Reversal plan

Remove the distribution and point clients at the ALB; or attach an ACM certificate to the ALB listener. About an hour.

## Verification

`curl -I https://<host>/api/v1/health` returns 200 with TLS; an HTTP request from outside is redirected or refused.
