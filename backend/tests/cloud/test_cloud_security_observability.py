import json
import logging

from app.cloud.observability import (
    JsonFormatter,
    emf_record,
    emit_metrics,
    request_id_var,
)
from app.cloud.security import (
    RateLimiter,
    TTLCache,
    generate_device_key,
    hash_key,
    verify_admin,
    verify_key,
)


def test_device_key_roundtrip_and_uniqueness():
    k1, k2 = generate_device_key(), generate_device_key()
    assert k1 != k2 and k1.startswith("agk_")
    assert verify_key(k1, hash_key(k1)) and not verify_key(k2, hash_key(k1))
    assert len(hash_key(k1)) == 64 and k1 not in hash_key(k1)


def test_admin_fails_closed():
    assert verify_admin("x", "x") is True
    assert verify_admin("x", "") is False  # unset token disables admin endpoints
    assert verify_admin(None, "x") is False
    assert verify_admin("y", "x") is False


def test_ttl_cache_expiry_and_invalidate():
    t = [0.0]
    c = TTLCache(10, clock=lambda: t[0])
    c.set("a", 1)
    assert c.get("a") == 1
    t[0] = 10
    assert c.get("a") is None
    c.set("b", 2)
    c.invalidate("b")
    assert c.get("b") is None and c.get("never") is None


def test_rate_limiter_window():
    t = [0.0]
    rl = RateLimiter(2, clock=lambda: t[0])
    assert rl.allow("k") and rl.allow("k") and not rl.allow("k")
    assert rl.allow("other")
    t[0] = 61
    assert rl.allow("k")


def test_emf_record_shape():
    r = emf_record(
        "AgriMonitor/Ingest",
        {"Service": "backend"},
        {"ReadingsIngested": (5, "Count")},
        {"x": 1},
        now_ms=1,
    )
    meta = r["_aws"]["CloudWatchMetrics"][0]
    assert meta["Namespace"] == "AgriMonitor/Ingest" and meta["Dimensions"] == [
        ["Service"]
    ]
    assert meta["Metrics"] == [{"Name": "ReadingsIngested", "Unit": "Count"}]
    assert (
        r["_aws"]["Timestamp"] == 1
        and r["ReadingsIngested"] == 5
        and r["Service"] == "backend"
        and r["x"] == 1
    )


def test_emit_metrics_writes_one_json_line(capsys):
    emit_metrics("NS", "svc", {"ProcessingErrors": (0, "Count")})
    line = capsys.readouterr().out.strip()
    assert json.loads(line)["ProcessingErrors"] == 0 and "\n" not in line


def test_json_formatter_includes_request_id_and_extras():
    token = request_id_var.set("rid-1")
    try:
        rec = logging.LogRecord("n", logging.INFO, "f", 1, "hello %s", ("w",), None)
        rec.device_id = "d1"
        out = json.loads(JsonFormatter().format(rec))
    finally:
        request_id_var.reset(token)
    assert (
        out["msg"] == "hello w"
        and out["request_id"] == "rid-1"
        and out["device_id"] == "d1"
        and out["level"] == "INFO"
    )
