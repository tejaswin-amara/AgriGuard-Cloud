# Runbook: backup restore drill (lifecycle Stage 8, at least every 90 days)

Run against a **scratch** environment, never production.

| Step | Command (pgBackRest) | Expect |
| :-: | :-- | :-- |
| 1 | `pgbackrest --stanza=main info` | latest full + incrementals listed |
| 2 | `pgbackrest --stanza=main --type=time --target="<UTC timestamp>" restore` | restore completes |
| 3 | start PostgreSQL, run `SELECT count(*) FROM <key table>` | matches expected order of magnitude |
| 4 | run the application's smoke tests against the restored copy | pass |
| 5 | record RTO (start to smoke-test pass) and RPO (target to last good transaction) | within the SLO |

On Kubernetes with CloudNativePG, restore into a new `Cluster` using `bootstrap.recovery` (see `cnpg-cluster.yaml`).

Record the date, operator, RTO, RPO and issues in the incident log, even when the drill passes.
