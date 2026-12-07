from __future__ import annotations

from datetime import UTC, datetime

from app.cloud.models import StoredReading
from app.cloud.settings import CloudSettings

ADMIN = {"X-Admin-Token": "admin-secret"}


def make_settings(**kw) -> CloudSettings:
    base = {
        "storage_backend": "memory",
        "admin_token": "admin-secret",
        "log_format": "text",
    }
    return CloudSettings(**(base | kw))


def now() -> datetime:
    return datetime.now(UTC).replace(microsecond=0)


def reading(
    ts: datetime, soil=40.0, temp=28.0, hum=60.0, device="d1", farm="f1"
) -> StoredReading:
    return StoredReading(
        device_id=device,
        farm_id=farm,
        ts=ts,
        soil_moisture_pct=soil,
        temperature_c=temp,
        humidity_pct=hum,
        received_at=ts,
    )


def payload(ts: datetime, soil=40.0, temp=28.0, hum=60.0) -> dict:
    return {
        "ts": ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "soil_moisture_pct": soil,
        "temperature_c": temp,
        "humidity_pct": hum,
    }
