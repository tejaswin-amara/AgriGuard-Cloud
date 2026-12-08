# API Contract (v1)

Base path `/api/v1`. JSON. The machine-readable contract is [`openapi.json`](openapi.json), generated from the code (`python scripts/export_openapi.py`); `backend/tests/cloud/test_cloud_openapi_drift.py` fails CI when this folder and the code disagree. This page explains behaviour the schema cannot.

## Authentication

| Caller | Mechanism | Notes |
| :-- | :-- | :-- |
| Device / simulator | Header `X-Device-Key: <key>` | Key shown once at registration; stored only as a SHA-256 hash; compared in constant time. Missing key, unknown device and wrong key return the same `401` |
| Operator (admin) | Header `X-Admin-Token: <token>` | Required for `POST /farms`, `POST /farms/{id}/devices`, `POST /internal/check-offline`. If `ADMIN_TOKEN` is empty the endpoints stay closed (fail closed) |
| Dashboard | none (demo) | Read endpoints and alert acknowledgement are open inside the demo; Cognito/OIDC is listed as future work |

## Endpoints

| Method | Path | Auth | Success | Errors |
| :-- | :-- | :-: | :-- | :-- |
| GET | `/health` | none | 200 liveness `{status, service, version, checks}`; **always 200** while the process serves, `status` may read `degraded` | none |
| GET | `/health/ready` | none | 200 when storage answers | 503 when it does not (monitoring only, never the ALB check) |
| POST | `/farms` | admin | 201 farm | 401, 409, 422 |
| GET | `/farms` | none | 200 `{farms}` | none |
| POST | `/farms/{farm_id}/devices` | admin | 201 incl. `api_key` (once) | 401, 404, 409, 422 |
| GET | `/farms/{farm_id}/devices` | none | 200 with `status` online/offline/unknown | 404 |
| POST | `/ingest/readings` | device | 202 `{accepted, rejected[]}` | 401, 413, 422, 429, 503 |
| GET | `/farms/{farm_id}/latest` | none | 200 latest reading per device | 404 |
| GET | `/devices/{device_id}/readings?from&to&limit` | none | 200 oldest first, `limit` 1 to 2000 (default 500) | 400, 404, 422 |
| GET | `/farms/{farm_id}/readings?from&to&interval` | none | 200 averages per bucket (`1m`, `5m`, `1h`), up to 5000 raw rows (`truncated` flag) | 400, 404 |
| GET | `/farms/{farm_id}/alerts?status=open\|all&limit` | none | 200 | 404 |
| POST | `/farms/{farm_id}/alerts/{alert_id}/ack` | none | 204 | 404 |
| POST | `/internal/check-offline` | admin | 200 `{checked, offline, alerts_created}`; call from a schedule | 401 |

Time ranges default to the last 24 hours; a range above 31 days returns `400 RANGE_TOO_LARGE`, and `from` after `to` returns `400 BAD_RANGE`.

## Ingest

```json
POST /api/v1/ingest/readings
X-Device-Key: <key>
{"device_id": "d001", "readings": [
  {"ts": "2026-12-01T09:30:00Z", "soil_moisture_pct": 27.4, "temperature_c": 31.2, "humidity_pct": 62.0}
]}
```

| Rule | Behaviour |
| :-- | :-- |
| Valid ranges | `soil_moisture_pct` and `humidity_pct` 0 to 100, `temperature_c` -10 to 60; unknown fields rejected |
| Timestamps | must carry a timezone, not more than 5 minutes in the future, not older than 7 days |
| Partial acceptance | each reading is validated alone; `202` lists `rejected: [{index, reason}]` for the bad ones |
| Nothing valid | `422 VALIDATION_ERROR` with `details` listing every rejection |
| Quality flag | values valid but outside the expected band (soil/humidity under 1 or over 99, temperature under -5 or over 55) are stored with `quality: "suspect"` |
| Size limits | body over 64 KB returns `413 BODY_TOO_LARGE`; more than 100 readings returns `413 BATCH_TOO_LARGE` |
| Rate limit | 120 requests per minute per device per instance, then `429 RATE_LIMITED` |
| Idempotency | the same `(device_id, ts)` overwrites; resending a batch is safe |
| Server fields | `source = "simulated"`, `received_at`, `farm_id`; clients cannot set them |
| Storage down | `503 STORAGE_UNAVAILABLE`; the simulator retries with backoff |

## Errors

```json
{"error": {"code": "VALIDATION_ERROR", "message": "temperature_c: Input should be less than or equal to 60", "request_id": "9f2c...", "details": []}}
```

`X-Request-ID` is accepted from the caller (or generated) and echoed in the response and every log line.

## Alerts

Evaluated after each ingest from the device's last readings: `LOW_SOIL_MOISTURE` (2 consecutive below 20%), `HEAT_STRESS` (3 consecutive above 38 °C), `FUNGAL_PRESSURE` (3 consecutive humidity 75% or more at 20 to 30 °C), `NODE_OFFLINE` (from `/internal/check-offline`). The alert id is `<UTC hour>~<RULE>~<device>`, so at most one alert per rule, device and hour exists even with several instances. These thresholds are heuristics for simulated data, not agronomic advice.
