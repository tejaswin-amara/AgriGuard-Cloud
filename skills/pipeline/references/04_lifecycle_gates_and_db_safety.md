# Lifecycle Exit Gates and Database Safety

## 1. Nine-stage exit gates

| Stage | Exit criteria |
| :-: | :-- |
| 1 Idea | Scope, non-goals and the riskiest assumption written down |
| 2 Architecture | ADR for the core stack; C4-style Mermaid diagram; data model; STRIDE model for auth/PII/public inputs; draft SLOs |
| 3 Implementation | Short-lived branches, Conventional Commits, CODEOWNERS; formatters, linters and type checkers pass locally and in CI |
| 4 Validation | Test pyramid (unit > integration > E2E); contract tests; no skipped test without an issue; branch coverage $\geq 90\%$ on core domain logic (pure business rules, parsers, money, authorization), not on glue code |
| 5 Security | 0 unresolved critical/high vulnerabilities; gitleaks pass; CycloneDX SBOM; SHA-pinned actions; license review against policy |
| 6 Deployment | IaC for every environment; immutable artifacts; rehearsed rollback; Expand-Migrate-Contract for every schema change |
| 7 Observability | OpenTelemetry; structured logs carrying trace IDs; symptom-based alerts with owners and runbooks; SLO burn alerts |
| 8 Maintenance | Automated dependency PRs with release-age cooldown; vulnerability SLAs enforced; backup restore test passed within the last 90 days |
| 9 Scale | Every scaling change justified by before/after measurements on the Scale Ladder |

## 2. Vulnerability SLAs

Measured from detection. Prioritize by exploitability, not severity alone.

| Severity | Remediate within |
| :-- | :-: |
| Actively exploited (CISA KEV or vendor-confirmed), any severity | 72 hours |
| Critical | 7 days |
| High | 30 days |
| Medium | 90 days |
| Low | Next scheduled dependency update |

Use EPSS and reachability to order work inside a tier. A finding that is not exploitable in context may be waived with a VEX statement or an issue that names the reason, an owner and an **expiry date** (maximum 90 days, then re-review). No silent suppressions.

## 3. Database change safety: Expand, Migrate, Contract

Every schema change that touches live data follows three releases. `scripts/lint_migration.py` checks the rules below (PostgreSQL default; `--dialect mysql` for the basics). Waive a rule only with `-- pipeline-lint: ignore M0xx <reason>`.

1. **Expand.** Add the new structure backward-compatibly: nullable or non-rewriting defaults, new tables, `CREATE INDEX CONCURRENTLY` with a lock timeout.
2. **Migrate.** Deploy code that dual-writes old and new; backfill in batches (`WHERE id > :last ORDER BY id LIMIT 1000`) outside the DDL transaction; validate row counts and checksums.
3. **Contract.** Deploy code that reads only the new structure; verify zero traffic on the old one; drop it in a later release.

```sql
SET lock_timeout = '2s';
SET statement_timeout = '15min';
CREATE INDEX CONCURRENTLY idx_users_email ON users (email);
-- afterwards: SELECT indisvalid FROM pg_index WHERE indexrelid = 'idx_users_email'::regclass;
-- an INVALID leftover from a failed run must be dropped and retried
```

| Rule | Severity | Problem | Safe pattern |
| :-: | :-: | :-- | :-- |
| M001 | high | DDL without `lock_timeout`: a blocked lock queues all traffic behind it | `SET lock_timeout`, retry on timeout |
| M002 | high | `CREATE INDEX` without `CONCURRENTLY` on an existing table | `CREATE INDEX CONCURRENTLY` |
| M003 | critical | `CONCURRENTLY` inside a transaction block (fails at runtime) | one statement, no transaction |
| M004 | high | `ADD COLUMN ... NOT NULL` without default | nullable, backfill, validated CHECK, then `SET NOT NULL` |
| M005 | high | Volatile default (`random()`, `gen_random_uuid()`, `clock_timestamp()`) rewrites the table | add without default, backfill, set default |
| M006 | high | `ALTER COLUMN TYPE` rewrites the table | new column, dual-write, switch, drop |
| M007 | medium | Rename breaks running code | expand/contract with a new name |
| M008 | high | `DROP COLUMN/TABLE/SCHEMA` outside Contract | verify zero traffic, later release |
| M009 | high | Foreign key validated inline | `NOT VALID`, then `VALIDATE CONSTRAINT` |
| M010 | medium | `CHECK` validated inline | `NOT VALID`, then `VALIDATE CONSTRAINT` |
| M011 | medium | `SET NOT NULL` scans the table | validated `CHECK (col IS NOT NULL)` first (PostgreSQL 12+) |
| M012 | high | `ALTER TYPE ... ADD VALUE` inside a transaction | run outside a transaction block |
| M013 | critical | `UPDATE`/`DELETE` without `WHERE` | batch with predicate |
| M014 | high | `TRUNCATE` | batch delete or detach a partition |
| M015 | high | `VACUUM FULL`, `CLUSTER`, `REINDEX` without `CONCURRENTLY` | `pg_repack`, `REINDEX CONCURRENTLY` |
| M016 | high | `LOCK TABLE` | narrowest lock mode, or none |
| M017 | high | `UNIQUE` constraint builds its index under lock | unique index concurrently, then `ADD CONSTRAINT ... USING INDEX` |
| M018 | medium | `DROP INDEX` without `CONCURRENTLY` | `DROP INDEX CONCURRENTLY` |
| M101 | medium | MySQL `ALTER TABLE` without explicit algorithm | `ALGORITHM=INSTANT/INPLACE, LOCK=NONE`, or gh-ost / pt-osc |

## 4. Scale Ladder

Climb one rung at a time, only when a measurement demands it, and record before/after numbers.

| Rung | Action | Tooling and cautions |
| :-: | :-- | :-- |
| 0 | Baseline: define SLOs, load-test the current system | `k6`, `hyperfine`, `slo_calc.py` |
| 1 | Query optimization and indexing; remove N+1 | `pg_stat_statements`, `pgbadger`, `EXPLAIN (ANALYZE, BUFFERS)`, concurrent indexes |
| 2 | Caching | HTTP `Cache-Control` and stale-while-revalidate; Valkey for hot results; define invalidation first |
| 3 | Vertical scale | Larger instance or faster storage; often cheaper than any later rung |
| 4 | Connection pooling and read replicas | PgBouncer in transaction mode (check prepared-statement support in your version); replicas add read-after-write lag: route only tolerant reads |
| 5 | Asynchronous queues | `pg-boss` or BullMQ for slow work; Temporal for multi-step durable workflows; idempotency keys |
| 6 | Partitioning and sharding | Declarative range/hash partitioning for append-only tables before sharding |
| 7 | Service decomposition | Split along measured domain seams with event-driven boundaries, never speculatively |
