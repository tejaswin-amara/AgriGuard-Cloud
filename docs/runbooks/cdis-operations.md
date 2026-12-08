# Project 14 operations runbook (additions to the base runbooks)

The base repository's `rollback.md`, `incident-response.md`, `dependency-outage.md`, `credential-rotation.md` and `database-restore.md` cover the original application. This file adds the cloud-specific procedures; copy a short pointer into each base runbook so responders find them.

## Rollback (service)

| Step | Action |
| :-: | :-- |
| 1 | Find the last good tag in ECR or in `deployments.json` |
| 2 | `cd infra/tofu && tofu apply -var "image_tag=<good tag>" -var 'alert_email=<email>'` (human step) |
| 3 | Watch EC2 > Auto Scaling > Instance refresh; targets turn healthy in both AZs |
| 4 | Verify `curl -i $API/health` and the dashboard; record the rollback in `deployments.json` (`failed: true`) |

## Incident response (alarm fired)

| Alarm | First checks | Likely cause and action |
| :-- | :-- | :-- |
| `agri-alb-5xx-high` or `agri-slo-avail-*` | `docker logs backend` via Session Manager; CloudWatch Logs Insights query `level = "ERROR"` | Storage errors: see dependency outage. Bad deploy: roll back |
| `agri-alb-unhealthy-hosts` | Target group health reasons; `/var/log/agri-bootstrap.log` | Container not running, image pull failure, or SG change; replace the instance (terminate it, the ASG recreates it) |
| `agri-platform-degraded` | Both of the above | Treat as an outage: roll back first, diagnose after |
| `agri-ingest-errors` | Error codes in logs | `STORAGE_UNAVAILABLE`: dependency outage. Validation spikes: a client sends bad data |
| `agri-ingest-silent` | Simulator process and its key | Simulator stopped or key rotated; restart it |
| `agri-ddb-write-throttles` | DynamoDB metrics, request rate | Load spike: on-demand adapts; confirm no hot key |
| `agri-cpu-high` | ASG instance count versus `asg_max` | Raise `asg_max` or reduce load |

Post-incident: write down timeline, cause, fix and one prevention; update this table.

## Dependency outage (DynamoDB)

`/health` stays 200 (targets are not drained); `/health/ready` returns 503; ingest returns `503 STORAGE_UNAVAILABLE` and the simulator backs off and retries. Check the AWS Health dashboard and the gateway endpoint route in `rt-app`. Recovery needs no restart. If a table was deleted, restore with [dynamodb-restore.md](dynamodb-restore.md).

## Credential rotation

| Secret | Procedure | Effect |
| :-- | :-- | :-- |
| Device key | Update the device item with a new `key_hash` (generate with `app.cloud.security`), give the new key to the device; or register a new device id and retire the old | A new key works at once; the old key can work up to 60 s on instances that cached it |
| Admin token | `aws ssm put-parameter --overwrite` with a new value, then start an instance refresh | Instances read the token at boot |
| CI access | Nothing to rotate: GitHub issues short-lived OIDC credentials; trust is limited to this repository and two environments | Review the role trust policy if the repository is renamed |

Never paste a key into chat, tickets or logs. If one leaks, rotate first, then investigate.
