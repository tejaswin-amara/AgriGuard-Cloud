# Data Model (DynamoDB)

On-demand billing, encryption and point-in-time recovery on. Every reading is **simulated**. Table definitions live in `backend/app/cloud/repositories/tables.py` (local and tests) and `infra/tofu/data.tf` (AWS); `test_cloud_infra_drift.py` fails when they disagree.

## Access patterns

| # | Pattern | Served by |
| :-: | :-- | :-- |
| AP1 | Latest reading per device (dashboard tiles) | `agri_readings` item `pk=DEV#<id>`, `sk=LATEST`, read with `BatchGetItem` |
| AP2 | Readings of one device in a time range | Query `pk=DEV#<id>#<YYYY-MM-DD>`, `sk between TS#a and TS#b`, one query per UTC day in range |
| AP3 | All readings of a farm in a time range | GSI `gsi_farm_ts` (`farm_id`, `ts`) |
| AP4 | List farms; list a farm's devices; find a device by id | `agri_farms`: farm `pk=FARM#<id>`, device `pk=DEVICE#<id>` (both `sk=META`); GSI `gsi_farm` (`farm_id`, `pk`) lists devices |
| AP5 | Open alerts of a farm, newest first | `agri_alerts` `farm_id` (hash), `sk=<UTC hour>~<RULE>~<device>` (range, descending) |
| AP6 | Node offline detection | `last_seen` on the device item; `POST /internal/check-offline` walks farms and devices, no table scan of readings |
| AP7 | Last N readings of a device up to a time (alert evaluation) | AP2 query descending, up to 3 UTC days |

## Tables

### `agri_farms`
| Attribute | Notes |
| :-- | :-- |
| `pk` (hash), `sk` (range) | `FARM#<id>` / `META` or `DEVICE#<id>` / `META` |
| `farm_id` | on both item types; GSI `gsi_farm` hash key, with `pk` as range key |
| farm item | `name`, `crop`, `lat`, `lon`, `timezone`, `created_at` |
| device item | `device_id`, `field`, `interval_seconds`, `key_hash` (SHA-256), `last_seen`, `created_at` |

Listing farms uses a filtered `Scan`; the table holds a handful of items, so this is acceptable and documented as a limit.

### `agri_readings`
| Attribute | Notes |
| :-- | :-- |
| `pk` (hash) | `DEV#<id>#<YYYY-MM-DD>` for readings (bounds partition size), `DEV#<id>` for `LATEST` |
| `sk` (range) | `TS#<ISO-8601 UTC>` or `LATEST` |
| `farm_id`, `ts` | on reading items only; GSI `gsi_farm_ts`. `LATEST` stores `farm` and `latest_ts` instead, so it never appears in the GSI |
| `soil_moisture_pct`, `temperature_c`, `humidity_pct` | numbers |
| `source` | always `simulated` |
| `quality` | `ok` or `suspect` |
| `received_at` | server time |
| `expires_at` | epoch seconds, **TTL attribute** (received + 90 days) |

`LATEST` is written with a condition (`latest_ts <= :t`), so an out-of-order older reading never replaces a newer one.

### `agri_alerts`
`farm_id`, `sk`, `rule`, `severity`, `device_id`, `message`, `value`, `ts`, `acknowledged`, `created_at`, `acknowledged_at`. Written with `attribute_not_exists(sk)`, so duplicates from several instances collapse.

## Alert rules (heuristics for simulated data)

| Rule | Condition | Severity |
| :-- | :-- | :-: |
| `LOW_SOIL_MOISTURE` | 2 consecutive readings below 20% | warning |
| `HEAT_STRESS` | 3 consecutive above 38 °C | critical |
| `FUNGAL_PRESSURE` | 3 consecutive with humidity 75% or more and 20 to 30 °C | warning |
| `NODE_OFFLINE` | no reading for 3 times the device interval | warning |

## Design decisions and limits

- **Alert state is not kept in instance memory.** Each rule is evaluated from the device's last readings, and the deterministic alert id makes the write idempotent (ADR-0010).
- **Device lookups are cached** for 60 seconds per instance. A rotated key works at once; a revoked key can still work for up to 60 seconds on an instance that cached it.
- **`LATEST` costs one extra write per batch.** Accepted at this scale (ADR-0010).
- **GSI hot key:** all readings of one farm share one GSI partition key. Fine for a dozen simulated nodes; the fix is a sharded key (`farm_id#<n>`).
- **TTL deletion is lazy** and can lag after `expires_at`.
- **Sizing:** 50 nodes at one reading per 10 s is about 5 writes per second. Autoscaling will not trigger organically; the load test drives it.
- **No PostgreSQL implementation was written.** The `Repository` interface and the in-memory repository exist; a PostgreSQL class is about one to two days of work (ADR-0004).
