# Runbook: DynamoDB point-in-time restore drill (Drill D6)

Run against the **dev** account, never against data you cannot recreate. Readings are simulated, so the drill is low risk; the evidence is the point.

| Step | Command | Expect |
| :-: | :-- | :-- |
| 1 | `aws dynamodb describe-continuous-backups --table-name agri_readings` | `PointInTimeRecoveryStatus: ENABLED` |
| 2 | `aws dynamodb restore-table-to-point-in-time --source-table-name agri_readings --target-table-name agri_readings_restore --restore-date-time <UTC ISO timestamp>` | status `CREATING`, then `ACTIVE` |
| 3 | `aws dynamodb scan --table-name agri_readings_restore --select COUNT` | count of the order expected at that time |
| 4 | Point a local backend at the restored table (`DDB_TABLE_READINGS=agri_readings_restore`) and run the smoke test (`GET /farms/{id}/latest`) | 200 with data |
| 5 | Record RTO (step 2 start to step 4 pass) and RPO (target time to the last item present) | write both in the report |
| 6 | `aws dynamodb delete-table --table-name agri_readings_restore` | restored copy removed (Tier 5 if the account is shared: ask first) |

A restore creates a new table; it does not overwrite the source. Table settings such as TTL and alarms are not always carried over, so recreate them by `tofu apply` if the restored table will be used. Record date, operator, RTO, RPO and issues even when the drill passes.
