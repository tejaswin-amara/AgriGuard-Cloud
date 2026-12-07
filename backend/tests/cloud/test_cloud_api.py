from datetime import timedelta

from cloud_helpers import ADMIN, now, payload
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

P = "/api/v1"


def ingest(client, device, key, readings, headers=None):
    h = {"X-Device-Key": key} if key else {}
    return client.post(
        f"{P}/ingest/readings",
        json={"device_id": device, "readings": readings},
        headers=h | (headers or {}),
    )


def new_device(c):
    fid = c.post(
        f"{P}/farms", json={"name": "n", "crop": "c", "lat": 1, "lon": 1}, headers=ADMIN
    ).json()["farm_id"]
    return c.post(f"{P}/farms/{fid}/devices", json={"field": "A"}, headers=ADMIN).json()


# ---- health
def test_health_is_liveness_and_stays_200_when_storage_is_down(client, mem_repo):
    assert client.get(f"{P}/health").json()["status"] == "healthy"
    mem_repo.healthy = False
    r = client.get(f"{P}/health")
    assert (
        r.status_code == 200 and r.json()["status"] == "degraded"
    )  # a shared outage must not drain every target
    assert client.get(f"{P}/health/ready").status_code == 503


# ---- admin and registration
def test_admin_endpoints_require_token(client, make_client):
    body = {"name": "n", "crop": "c", "lat": 1, "lon": 1}
    assert client.post(f"{P}/farms", json=body).status_code == 401
    assert (
        client.post(
            f"{P}/farms", json=body, headers={"X-Admin-Token": "wrong"}
        ).status_code
        == 401
    )
    assert (
        make_client(admin_token="")
        .post(f"{P}/farms", json=body, headers=ADMIN)
        .status_code
        == 401
    )  # fail closed
    assert client.post(f"{P}/farms", json=body, headers=ADMIN).status_code == 201


def test_farm_and_device_lifecycle(client, mem_repo):
    body = {"farm_id": "f001", "name": "n", "crop": "rice", "lat": 17.4, "lon": 78.4}
    assert client.post(f"{P}/farms", json=body, headers=ADMIN).status_code == 201
    assert client.post(f"{P}/farms", json=body, headers=ADMIN).status_code == 409
    assert client.get(f"{P}/farms").json()["farms"][0]["farm_id"] == "f001"
    assert (
        client.post(
            f"{P}/farms/none/devices", json={"field": "A"}, headers=ADMIN
        ).status_code
        == 404
    )
    d = client.post(
        f"{P}/farms/f001/devices",
        json={"device_id": "d001", "field": "A"},
        headers=ADMIN,
    ).json()
    assert d["api_key"].startswith("agk_")
    assert (
        client.post(
            f"{P}/farms/f001/devices",
            json={"device_id": "d001", "field": "A"},
            headers=ADMIN,
        ).status_code
        == 409
    )
    stored = mem_repo.get_device("d001")
    assert "api_key" not in stored and d["api_key"] not in str(
        stored
    )  # only the hash is stored
    listing = client.get(f"{P}/farms/f001/devices").json()["devices"]
    assert listing[0]["status"] == "unknown" and "key_hash" not in listing[0]
    assert client.get(f"{P}/farms/none/devices").status_code == 404


# ---- ingestion
def test_ingest_ok_sets_simulated_and_updates_latest(client, farm_device):
    fid, did, key = farm_device
    r = ingest(client, did, key, [payload(now())])
    assert r.status_code == 202 and r.json() == {"accepted": 1, "rejected": []}
    latest = client.get(f"{P}/farms/{fid}/latest").json()["devices"][0]
    assert latest["status"] == "online" and latest["reading"]["source"] == "simulated"
    assert latest["reading"]["received_at"] and latest["reading"]["quality"] == "ok"


def test_ingest_auth_failures_are_indistinguishable(client, farm_device):
    _fid, did, key = farm_device
    wrong = ingest(client, did, "agk_wrong", [payload(now())])
    unknown = ingest(client, "d-unknown", key, [payload(now())])
    missing = ingest(client, did, None, [payload(now())])
    assert wrong.status_code == unknown.status_code == missing.status_code == 401
    assert wrong.json()["error"]["message"] == unknown.json()["error"]["message"]


def test_ingest_partial_acceptance_and_reasons(client, farm_device):
    _, did, key = farm_device
    t = now()
    r = ingest(
        client,
        did,
        key,
        [
            payload(t),
            payload(t, soil=140),
            payload(t + timedelta(hours=1)),
            {"bogus": 1},
        ],
    )
    body = r.json()
    assert r.status_code == 202 and body["accepted"] == 1
    assert [x["index"] for x in body["rejected"]] == [1, 2, 3]
    assert "future" in body["rejected"][1]["reason"]


def test_ingest_all_invalid_is_422_with_details_and_request_id(client, farm_device):
    _, did, key = farm_device
    r = ingest(
        client, did, key, [payload(now(), temp=99)], headers={"X-Request-ID": "rid-42"}
    )
    err = r.json()["error"]
    assert (
        r.status_code == 422
        and err["code"] == "VALIDATION_ERROR"
        and err["details"][0]["index"] == 0
    )
    assert err["request_id"] == "rid-42" and r.headers["X-Request-ID"] == "rid-42"


def test_ingest_rejects_old_timestamp_and_flags_suspect(client, farm_device):
    fid, did, key = farm_device
    t = now()
    assert ingest(client, did, key, [payload(t - timedelta(days=8))]).status_code == 422
    assert (
        ingest(client, did, key, [payload(t, soil=0.0)]).status_code == 202
    )  # valid but outside the expected band
    assert (
        client.get(f"{P}/farms/{fid}/latest").json()["devices"][0]["reading"]["quality"]
        == "suspect"
    )


def test_ingest_limits(client, farm_device):
    _, did, key = farm_device
    assert ingest(client, did, key, [payload(now())] * 101).status_code == 413
    big = client.post(
        f"{P}/ingest/readings",
        content=b"x" * 70000,
        headers={"X-Device-Key": key, "Content-Type": "application/json"},
    )
    assert big.status_code == 413 and big.json()["error"]["code"] == "BODY_TOO_LARGE"
    assert (
        client.post(
            f"{P}/ingest/readings", json={"device_id": "bad id!", "readings": [{}]}
        ).status_code
        == 422
    )


def test_ingest_rate_limit_per_device(make_client):
    c = make_client(ingest_rate_per_minute=2)
    d = new_device(c)
    codes = [
        ingest(c, d["device_id"], d["api_key"], [payload(now())]).status_code
        for _ in range(3)
    ]
    assert codes == [202, 202, 429]


def test_ingest_storage_failure_is_503_and_emits_error_metrics(
    client, farm_device, mem_repo, capsys
):
    _, did, key = farm_device
    capsys.readouterr()
    mem_repo.healthy = False
    r = ingest(client, did, key, [payload(now())])
    out = capsys.readouterr().out
    assert r.status_code == 503 and r.json()["error"]["code"] == "STORAGE_UNAVAILABLE"
    assert '"DynamoDBWriteFailures": 1' in out and '"ProcessingErrors": 1' in out


def test_ingest_emits_success_metrics(client, farm_device, capsys):
    _, did, key = farm_device
    capsys.readouterr()
    ingest(client, did, key, [payload(now()), payload(now(), soil=500)])
    out = capsys.readouterr().out
    assert (
        '"ReadingsIngested": 1' in out
        and '"ValidationRejects": 1' in out
        and "IngestLatencyMs" in out
    )


def test_ingest_is_idempotent_for_same_timestamp(client, farm_device):
    _fid, did, key = farm_device
    p = payload(now())
    assert (
        ingest(client, did, key, [p]).status_code == 202
        and ingest(client, did, key, [p]).status_code == 202
    )
    assert client.get(f"{P}/devices/{did}/readings").json()["count"] == 1


def test_key_rotation_takes_effect_within_the_cache_ttl(make_client, mem_repo):
    from app.cloud.security import generate_device_key, hash_key

    def setup(c):
        d = new_device(c)
        assert (
            ingest(c, d["device_id"], d["api_key"], [payload(now())]).status_code == 202
        )  # primes the cache
        return d

    # Default cache (60 s): the new key works at once; the old key is rejected after one failed lookup.
    c = make_client()
    d = setup(c)
    new = generate_device_key()
    mem_repo.devices[d["device_id"]]["key_hash"] = hash_key(new)
    assert (
        ingest(
            c, d["device_id"], new, [payload(now() - timedelta(seconds=2))]
        ).status_code
        == 202
    )
    assert (
        ingest(
            c, d["device_id"], d["api_key"], [payload(now() - timedelta(seconds=1))]
        ).status_code
        == 401
    )

    # No cache: revocation is immediate. With the cache, a revoked key can work until the entry expires (<= 60 s).
    c0 = make_client(device_cache_seconds=0)
    d0 = setup(c0)
    mem_repo.devices[d0["device_id"]]["key_hash"] = hash_key(generate_device_key())
    assert (
        ingest(
            c0, d0["device_id"], d0["api_key"], [payload(now() - timedelta(seconds=3))]
        ).status_code
        == 401
    )


@settings(
    max_examples=25,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(
    st.floats(0, 100, allow_nan=False),
    st.floats(-10, 60, allow_nan=False),
    st.floats(0, 100, allow_nan=False),
)
def test_property_every_in_range_reading_is_accepted(make_client, soil, temp, hum):
    c = make_client()
    d = new_device(c)
    assert (
        ingest(
            c, d["device_id"], d["api_key"], [payload(now(), soil, temp, hum)]
        ).status_code
        == 202
    )


@settings(
    max_examples=25,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(st.one_of(st.floats(100.01, 1e6), st.floats(-1e6, -0.01)))
def test_property_out_of_range_humidity_never_accepted(make_client, hum):
    c = make_client()
    d = new_device(c)
    assert (
        ingest(c, d["device_id"], d["api_key"], [payload(now(), hum=hum)]).status_code
        == 422
    )


# ---- reads
def test_device_and_farm_readings(client, farm_device):
    fid, did, key = farm_device
    t = now()
    ingest(
        client,
        did,
        key,
        [payload(t - timedelta(minutes=m), soil=30 + m) for m in (1, 2, 7)],
    )
    r = client.get(f"{P}/devices/{did}/readings").json()
    assert r["count"] == 3 and [x["ts"] for x in r["readings"]] == sorted(
        x["ts"] for x in r["readings"]
    )
    agg = client.get(f"{P}/farms/{fid}/readings", params={"interval": "5m"}).json()
    assert agg["source"] == "simulated" and sum(b["n"] for b in agg["buckets"]) == 3
    assert client.get(f"{P}/devices/nope/readings").status_code == 404
    assert client.get(f"{P}/farms/nope/readings").status_code == 404
    assert client.get(f"{P}/farms/nope/latest").status_code == 404


def test_range_validation(client, farm_device):
    _, did, _ = farm_device
    far = {"from": "2026-01-01T00:00:00Z", "to": "2026-06-01T00:00:00Z"}
    assert (
        client.get(f"{P}/devices/{did}/readings", params=far).json()["error"]["code"]
        == "RANGE_TOO_LARGE"
    )
    rev = {"from": "2026-02-01T00:00:00Z", "to": "2026-01-01T00:00:00Z"}
    assert (
        client.get(f"{P}/devices/{did}/readings", params=rev).json()["error"]["code"]
        == "BAD_RANGE"
    )
    assert (
        client.get(f"{P}/devices/{did}/readings", params={"limit": 0}).status_code
        == 422
    )


# ---- alerts
def test_alert_flow_dedupes_and_can_be_acknowledged(client, farm_device):
    fid, did, key = farm_device
    t = now()
    hot = [payload(t - timedelta(seconds=s), temp=41) for s in (30, 20, 10)]
    assert ingest(client, did, key, hot).status_code == 202
    ingest(client, did, key, [payload(t, temp=42)])  # same hour: still one alert
    alerts = client.get(f"{P}/farms/{fid}/alerts").json()["alerts"]
    assert [a["rule"] for a in alerts] == ["HEAT_STRESS"] and alerts[0][
        "severity"
    ] == "critical"
    aid = alerts[0]["alert_id"]
    assert client.post(f"{P}/farms/{fid}/alerts/{aid}/ack").status_code == 204
    assert client.get(f"{P}/farms/{fid}/alerts").json()["alerts"] == []
    assert (
        len(
            client.get(f"{P}/farms/{fid}/alerts", params={"status": "all"}).json()[
                "alerts"
            ]
        )
        == 1
    )
    assert client.post(f"{P}/farms/{fid}/alerts/missing/ack").status_code == 404
    assert client.get(f"{P}/farms/nope/alerts").status_code == 404


def test_check_offline_creates_one_alert_per_hour(client, farm_device):
    _fid, did, key = farm_device
    assert client.post(f"{P}/internal/check-offline").status_code == 401
    first = client.post(f"{P}/internal/check-offline", headers=ADMIN).json()
    again = client.post(f"{P}/internal/check-offline", headers=ADMIN).json()
    assert (
        first == {"checked": 1, "offline": 1, "alerts_created": 1}
        and again["alerts_created"] == 0
    )
    ingest(client, did, key, [payload(now())])  # device reports in: no longer offline
    assert (
        client.post(f"{P}/internal/check-offline", headers=ADMIN).json()["offline"] == 0
    )


def test_unhandled_error_returns_500_shape(client, mem_repo, monkeypatch):
    monkeypatch.setattr(mem_repo, "list_farms", lambda: 1 / 0)
    r = client.get(f"{P}/farms")
    assert r.status_code == 500 and r.json()["error"]["code"] == "INTERNAL_ERROR"
