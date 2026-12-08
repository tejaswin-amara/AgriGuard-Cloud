# ADR-0005: EC2 Auto Scaling Group instead of ECS or Fargate

- **Status:** Proposed
- **Date:** 2026-11-25
- **Deciders:** Tejaswin Amara, Sai Ram Pragnay Murikipudi, Namish Aditya Vallala (review: Divya Priya Degala)
- **Supersedes:** none

## Context

The problem statement requires the containerized application to be deployed on EC2 instances with Auto Scaling and load balancing.

## Decision drivers (with measurements)

| Driver | Target / measured value |
| :-- | :-- |
| Matches the stated requirement | Containers on EC2, ASG, ALB (graded wording) |
| Scale-out time | New instance healthy behind the ALB in under 5 minutes (ASG activity history) |
| Team effort | Bootstrap script under 100 lines; no cluster to learn |
| Image size | Slim image pulls in under 60 s from ECR in-region |

## Considered options

| Option | Pros | Cons | Reversal cost |
| :-- | :-- | :-- | :-- |
| Do nothing (single EC2 instance, Docker Compose) | Simplest | No scaling, no high availability, fails the requirement | Low |
| A: ASG of EC2 instances running Compose behind an ALB | Exactly the requirement; whole-instance scaling is easy to explain | We own patching and bootstrap; slower than container scaling | Medium: containers port to ECS unchanged |
| B: ECS on EC2 or Fargate | Better orchestration, task-level scaling | Deviates from the wording; extra concepts and IAM | Medium |

## Decision outcome

Chosen: **A**, because it meets the requirement directly and keeps the learning load on networking and observability, which are graded.

## Consequences

- Positive: simple mental model; evidence of scale-out is an ASG activity log.
- Negative / debt created: patching via instance refresh; user-data bootstrap must be idempotent.
- Follow-ups: ECS listed as future work in the report (owner: infra lead).

## Reversal plan

Images are already OCI containers in ECR. Create an ECS service per container, point the target group at it, retire the ASG. About 2 days.

## Verification

Drill D1 (terminate an instance) and D3 (load ramp) in the [observability plan](../observability.md). Re-check at demo rehearsal.
