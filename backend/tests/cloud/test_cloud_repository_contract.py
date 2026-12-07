"""One contract, run against the in-memory and the (moto) DynamoDB repositories."""

from datetime import timedelta

from app.cloud.alerts import Alert
from app.cloud.models import utcnow
from cloud_helpers import now, reading


def test_farms_and_devices(repo):
    repo.put_farm(
        {
            "farm_id": "f1",
            "name": "N",
            "crop": "rice",
            "lat": 17.4,
            "lon": 78.4,
            "timezone": "Asia/Kolkata",
        }
    )
    assert repo.get_farm("f1")["name"] == "N"
    assert repo.get_farm("nope") is None
    assert [f["farm_id"] for f in repo.list_farms()] == ["f1"]
    repo.put_device(
        {
            "device_id": "d1",
            "farm_id": "f1",
            "field": "A",
            "key_hash": "h",
            "interval_seconds": 10,
        }
    )
    repo.put_device(
        {
            "device_id": "d2",
            "farm_id": "f2",
            "field": "B",
            "key_hash": "h",
            "interval_seconds": 10,
        }
    )
    assert repo.get_device("d1")["farm_id"] == "f1"
    assert [d["device_id"] for d in repo.list_devices("f1")] == ["d1"]


def test_touch_device_is_monotonic(repo):
    repo.put_device(
        {
            "device_id": "d1",
            "farm_id": "f1",
            "field": "A",
            "key_hash": "h",
            "interval_seconds": 10,
        }
    )
    t = now()
    repo.touch_device("d1", t)
    repo.touch_device("d1", t - timedelta(hours=1))  # older must not win
    assert repo.get_device("d1")["last_seen"].startswith(
        t.strftime("%Y-%m-%dT%H:%M:%S")
    )
    repo.touch_device("missing", t)  # no error, no phantom device
    assert repo.get_device("missing") is None


def test_latest_keeps_newest_and_overwrites_duplicates(repo):
    t = now()
    repo.put_readings([reading(t, soil=30)], 90)
    repo.put_readings(
        [reading(t - timedelta(minutes=5), soil=99)], 90
    )  # older: latest unchanged
    repo.put_readings([reading(t, soil=31)], 90)  # same key: idempotent overwrite
    latest = repo.get_latest(["d1", "unknown"])
    assert len(latest) == 1 and latest[0].soil_moisture_pct == 31
    assert (
        len(repo.range("d1", t - timedelta(hours=1), t + timedelta(minutes=1), 100))
        == 2
    )


def test_range_spans_days_in_order_and_respects_limit(repo):
    t = now()
    rows = [reading(t - timedelta(hours=h)) for h in (50, 30, 26, 2, 1)]
    repo.put_readings(rows, 90)
    got = repo.range("d1", t - timedelta(hours=60), t, 100)
    assert [r.ts for r in got] == sorted(r.ts for r in rows)
    assert len(repo.range("d1", t - timedelta(hours=60), t, 2)) == 2
    assert repo.range("d1", t - timedelta(hours=60), t - timedelta(hours=55), 10) == []


def test_farm_range_and_recent(repo):
    t = now()
    repo.put_readings(
        [reading(t - timedelta(minutes=m), device="d1") for m in (1, 2, 3)], 90
    )
    repo.put_readings([reading(t - timedelta(minutes=1), device="d2")], 90)
    repo.put_readings([reading(t, device="d3", farm="other")], 90)
    assert len(repo.farm_range("f1", t - timedelta(hours=1), t, 100)) == 4
    assert len(repo.farm_range("f1", t - timedelta(hours=1), t, 2)) == 2
    last2 = repo.recent("d1", 2, t)
    assert [r.ts for r in last2] == [t - timedelta(minutes=2), t - timedelta(minutes=1)]
    assert repo.recent("d1", 10, t - timedelta(minutes=2))[-1].ts == t - timedelta(
        minutes=2
    )


def test_alert_dedupe_list_and_ack(repo):
    a = Alert("HEAT_STRESS", "critical", "d1", "f1", "hot", 40.0, utcnow())
    assert repo.put_alert(a) is True
    assert (
        repo.put_alert(a) is False
    )  # deterministic id: second instance cannot duplicate
    assert [x["alert_id"] for x in repo.list_alerts("f1", "open", 10)] == [a.alert_id]
    assert repo.ack_alert("f1", a.alert_id) is True
    assert repo.list_alerts("f1", "open", 10) == []
    assert len(repo.list_alerts("f1", "all", 10)) == 1
    assert repo.ack_alert("f1", "missing") is False
