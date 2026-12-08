# ADR-0004: DynamoDB for sensor readings

- **Status:** Proposed
- **Date:** 2026-11-25
- **Deciders:** Tejaswin Amara, Sai Ram Pragnay Murikipudi, Namish Aditya Vallala (review: Divya Priya Degala)
- **Supersedes:** none

## Context

The brief allows DynamoDB or PostgreSQL for time-series sensor data. AgriGuard-AI already runs PostgreSQL with SQLModel and Alembic. The store must hold historical readings, serve latest-per-device and time-range queries, and need little operational work on a student account.

## Decision drivers (with measurements)

| Driver | Target / measured value |
| :-- | :-- |
| Write rate | About 5 writes/s for 50 nodes at one reading per 10 s (simulator config); load test to 200 virtual users |
| Dashboard query latency | p95 < 500 ms for a 24 h range (Locust report, [test plan](../../cdis/05-TEST-PLAN.md)) |
| Operations | No patching, no instance to size; recoverable via point-in-time recovery |
| Cost | Near zero at this volume on on-demand billing; confirm with Infracost and the account budget |
| Retention | Raw readings expire after 90 days without a cron job |

## Considered options

| Option | Pros | Cons | Reversal cost |
| :-- | :-- | :-- | :-- |
| Do nothing (PostgreSQL on RDS via existing SQLModel) | Reuses code, SQL analytics, familiar | Hourly instance cost, patching, Multi-AZ cost, manual retention | Low; already exists |
| A: DynamoDB (3 tables, device-day partitions, TTL) | Serverless, native TTL, scales with the load test, no idle cost | Access patterns fixed up front, no joins, aggregation in the API | About 1 to 2 days: write a PostgreSQL class behind the same `Repository` interface |
| B: DynamoDB single-table design | One table, fewer resources | Harder for the team to explain and test | Medium |

## Decision outcome

Chosen: **A**, because it meets the write and retention drivers with no operations work and matches the submitted abstract. The `Repository` interface (with an in-memory implementation for tests) keeps storage replaceable; a PostgreSQL implementation was **not** written.

## Consequences

- Positive: no database host to patch; TTL replaces a cleanup job; cheap while idle.
- Negative / debt created: key design must be right early ([data model](../data-model.md)); farm-level GSI shares one partition key (documented limit).
- Follow-ups: decide the `LATEST` item versus newest-item query in Sprint 1 (owner: backend lead).

## Reversal plan

Implement a PostgreSQL `Repository`, export items with DynamoDB export to S3, load with a one-off script. Estimated 1 to 2 days for the demo data volume; no data is lost because readings are simulated and reproducible.

## Verification

Moto-based repository tests in CI; Locust run shows p95 within target; PITR restore drill D6. Re-check after Sprint 5.
