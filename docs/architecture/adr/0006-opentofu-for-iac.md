# ADR-0006: OpenTofu for infrastructure as code

- **Status:** Proposed
- **Date:** 2026-11-25
- **Deciders:** Tejaswin Amara, Sai Ram Pragnay Murikipudi, Namish Aditya Vallala (review: Divya Priya Degala)
- **Supersedes:** none

## Context

Infrastructure must be reproducible, reviewable and removable (cost control). The pipeline standard names OpenTofu (MPL-2.0) as the default IaC tool and treats BUSL-licensed software as DENY for hosted use.

## Decision drivers (with measurements)

| Driver | Target / measured value |
| :-- | :-- |
| Licence | MPL-2.0 is ALLOW for hosted and dev-tool in the licence policy |
| Reproducibility | `tofu apply` from an empty account yields a working URL; `tofu destroy` leaves no billable resource |
| Module ecosystem | Registry modules are usable but were not needed |
| Gate support | `tofu validate`, tflint and Checkov run in CI (gate class C18) |

## Considered options

| Option | Pros | Cons | Reversal cost |
| :-- | :-- | :-- | :-- |
| Do nothing (console clicking) | No tooling | Not reproducible, no review, poor evidence, easy to leave cost running | n/a |
| A: OpenTofu | FOSS, HCL, registry modules, standard gate | State handling to learn | Low: HCL is largely Terraform-compatible |
| B: Terraform | Most tutorials | BUSL licence, not FOSS | Low |
| C: AWS CDK or CloudFormation | AWS-native | AWS-only, heavier for a small team | Medium |

## Decision outcome

Chosen: **A**, because it satisfies the licence and reproducibility drivers and plugs into the standard IaC gate. Everything is hand-written resources (no registry modules): the network design is graded, and a small stack stays easier to explain and to pin without third-party module versions.

## Consequences

- Positive: reviewed plans in PRs; one-command teardown.
- Negative / debt created: state must be protected; module versions need pinning and the 14-day cooldown.
- Follow-ups: decide remote state (S3 + lock) versus local for the demo in Sprint 0.

## Reversal plan

HCL remains compatible with Terraform for most resources; switch the binary and re-init. About half a day.

## Verification

`tofu validate`, tflint and Checkov green in `infra.yml`; teardown rehearsal shows an empty Billing view.
