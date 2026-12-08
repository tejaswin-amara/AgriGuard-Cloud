# ADR-0010: Service design choices (LATEST item, device cache, admin token, stdlib observability)

- **Status:** Proposed
- **Date:** 2026-11-25
- **Deciders:** Tejaswin Amara, Sai Ram Pragnay Murikipudi, Namish Aditya Vallala (review: Divya Priya Degala)
- **Supersedes:** none

## Context

Sprint 1 raised four decisions the earlier ADRs left open: how to serve "latest reading per device", how to authenticate devices without doubling DynamoDB reads, how to protect registration endpoints, and how to emit logs and CloudWatch metrics. The reuse ladder in the pipeline standard prefers the standard library over a new dependency when the code is small.

## Decision drivers (with measurements)

| Driver | Target / measured value |
| :-- | :-- |
| Dashboard latest query | One `BatchGetItem` for all devices of a farm, no range query |
| Ingest write cost | At most 2 writes per accepted batch (readings plus `LATEST`) |
| Auth overhead | At most one device read per device per 60 s per instance |
| Dependency count in the deployed image | Only what the API needs: FastAPI, uvicorn, pydantic, boto3 |
| Code size of the replaced libraries | EMF record, JSON log formatter, rate limiter, TTL cache: about 150 lines in total, covered by tests (98% line coverage) |

## Considered options

| Decision | Do nothing | Option A (chosen) | Option B |
| :-- | :-- | :-- | :-- |
| Latest reading | Query the newest item of today's partition per device | `LATEST` item per device, conditional overwrite | DynamoDB Streams into a view table |
| Device auth | Read the device on every ingest | In-process 60 s cache, one forced re-read on mismatch | Shared cache (ElastiCache) |
| Registration | Open endpoints | `X-Admin-Token`, fail closed when unset | Cognito or IAM auth |
| Metrics and logs | `print` | stdlib EMF line and JSON formatter | aws-embedded-metrics, structlog, tenacity, slowapi |

## Decision outcome

Chosen: **A** for all four. `LATEST` with a conditional write is simple and order-safe. The cache is small and bounded. The admin token needs no extra service and fails closed. Four planned runtime libraries are replaced by tested stdlib code, which shrinks the supply-chain surface the adoption gate must vet.

## Consequences

- Positive: fewer dependencies, no network call for metrics, behaviour pinned by tests.
- Negative / debt created: a revoked device key can work for up to 60 s on an instance that cached it; rate limiting is per instance; the admin token is a shared secret rather than per-user identity.
- Follow-ups: replace the admin token with Cognito/OIDC if the dashboard gains users; shard the farm GSI key if a farm exceeds a few dozen devices.

## Reversal plan

Each piece sits behind one function or class (`TTLCache`, `RateLimiter`, `emit_metrics`, `JsonFormatter`), so swapping in a library is under a day. Dropping `LATEST` means querying the newest item per device (a few lines in `get_latest`).

## Verification

`backend/tests/cloud` (rotation, rate limit, EMF shape, auth failures, idempotency); drills D2 and D5 in the observability plan; load test shows no DynamoDB throttling. Re-check after Sprint 5.
