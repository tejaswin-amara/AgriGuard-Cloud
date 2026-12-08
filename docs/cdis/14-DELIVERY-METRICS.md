# Delivery metrics (DORA)

Free evidence for the report: the pipeline bundle computes the five DORA metrics from a list of deployments. They are directional for a three-person project, never a ranking.

## Record each deployment

Append one object per `tofu apply` that changed the running service to `docs/evidence/deployments.json`:

```json
[
  {"deployed_at": "2026-12-08T10:30:00Z", "first_commit_at": "2026-12-07T16:00:00Z",
   "failed": false, "rework": false, "restored_at": null}
]
```

Set `failed` when the deploy needed a rollback or hotfix, `rework` for an unplanned follow-up deploy, and `restored_at` to the time service returned.

## Compute

```bash
python skills/pipeline/scripts/dora_calc.py docs/evidence/deployments.json
```

Report deployment frequency, lead time for changes, change fail rate, failed-deployment recovery time and rework rate, with the sample size, and say that the figures describe this project only.
