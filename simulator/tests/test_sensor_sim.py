import argparse
import io
import json
import random
import sys
import urllib.error
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import sensor_sim as sim

T0 = datetime(2026, 12, 1, 6, 0, tzinfo=UTC)
P = sim.Profile("d1")


class Resp:
    def __init__(self, status):
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def http_error(code):
    return urllib.error.HTTPError("u", code, "m", {}, io.BytesIO(b""))


def test_values_stay_inside_api_validation_bounds_for_a_week():
    for scenario in ("normal", "heatwave", "drought", "humid"):
        for i in range(7 * 24 * 6):
            r = sim.generate(P, T0 + timedelta(minutes=10 * i), scenario)
            assert 0 <= r["soil_moisture_pct"] <= 100 and 0 <= r["humidity_pct"] <= 100
            assert -10 <= r["temperature_c"] <= 60


def test_deterministic_per_seed_and_time():
    assert sim.generate(P, T0) == sim.generate(P, T0)
    assert sim.generate(P, T0) != sim.generate(sim.Profile("d1", seed=2), T0)


def test_scenarios_trigger_the_alert_conditions():
    assert sim.generate(P, T0, "offline") is None
    assert sim.generate(P, T0, "drought")["soil_moisture_pct"] < 20
    assert sim.generate(P, T0, "heatwave")["temperature_c"] > 38
    h = sim.generate(P, T0, "humid")
    assert h["humidity_pct"] >= 75 and 20 <= h["temperature_c"] <= 30


def test_daily_cycle_is_warmer_in_the_afternoon():
    morning = sim.generate(sim.Profile("d1"), T0.replace(hour=3))["temperature_c"]
    afternoon = sim.generate(sim.Profile("d1"), T0.replace(hour=15))["temperature_c"]
    assert afternoon > morning + 5


def test_backoff_is_bounded_and_jittered():
    d = sim.backoff_delays(8, base=1, cap=10, rng=random.Random(0))
    assert len(d) == 8 and all(0 <= x <= 10 for x in d) and len(set(d)) > 1


def test_post_retries_transient_errors_then_succeeds():
    seq = iter([http_error(503), http_error(429), Resp(202)])
    slept = []

    def opener(req, timeout):
        r = next(seq)
        if isinstance(r, Exception):
            raise r
        return r

    assert (
        sim.post_batch("http://x", "d1", "k", [{}], opener=opener, sleep=slept.append)
        == 202
    )
    assert len(slept) == 2


def test_post_does_not_retry_client_errors():
    calls = []

    def opener(req, timeout):
        calls.append(1)
        raise http_error(401)

    assert (
        sim.post_batch("http://x", "d1", "k", [{}], opener=opener, sleep=lambda s: None)
        == 401
    )
    assert len(calls) == 1


def test_post_reports_network_failure_after_all_attempts():
    def opener(req, timeout):
        raise urllib.error.URLError("down")

    assert (
        sim.post_batch(
            "http://x", "d1", "k", [{}], attempts=3, opener=opener, sleep=lambda s: None
        )
        == 0
    )


def test_post_sends_key_header_and_json_body():
    seen = {}

    def opener(req, timeout):
        seen["key"] = req.get_header("X-device-key")
        seen["body"] = json.loads(req.data)
        return Resp(202)

    sim.post_batch("http://x/api/v1", "d1", "secret", [{"a": 1}], opener=opener)
    assert seen["key"] == "secret" and seen["body"] == {
        "device_id": "d1",
        "readings": [{"a": 1}],
    }


def test_load_devices_and_run_once(tmp_path, monkeypatch):
    f = tmp_path / "d.json"
    f.write_text(
        json.dumps([{"device_id": "d1", "api_key": "k", "profile": {"base_temp": 31}}])
    )
    devs = sim.load_devices(str(f))
    assert devs[0][0].base_temp == 31 and devs[0][1] == "k"
    monkeypatch.setattr(sim, "post_batch", lambda *a, **k: 202)
    ns = argparse.Namespace(
        api="http://x",
        devices=str(f),
        interval=0,
        batch=1,
        scenario="normal",
        once=True,
    )
    assert sim.run(ns) == 0
    monkeypatch.setattr(sim, "post_batch", lambda *a, **k: 401)
    assert sim.run(ns) == 1
