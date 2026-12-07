"""Domain and API models. Every stored reading is simulated and says so."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

SOURCE = "simulated"
ID_PATTERN = r"^[A-Za-z0-9_-]{1,64}$"

# Hard validation bounds (reject outside) and agronomic "suspect" band (store but flag).
TEMP_RANGE = (-10.0, 60.0)
PCT_RANGE = (0.0, 100.0)
SUSPECT_TEMP = (-5.0, 55.0)
SUSPECT_PCT = (1.0, 99.0)
MAX_FUTURE = timedelta(minutes=5)
MAX_AGE = timedelta(days=7)


def utcnow() -> datetime:
    return datetime.now(UTC)


def iso(dt: datetime) -> str:
    return dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(value: str) -> datetime:
    return datetime.fromisoformat(value).astimezone(UTC)


class ReadingIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ts: datetime
    soil_moisture_pct: float = Field(ge=PCT_RANGE[0], le=PCT_RANGE[1])
    temperature_c: float = Field(ge=TEMP_RANGE[0], le=TEMP_RANGE[1])
    humidity_pct: float = Field(ge=PCT_RANGE[0], le=PCT_RANGE[1])


class IngestRequest(BaseModel):
    """Items stay raw so one bad reading does not reject the whole batch."""

    model_config = ConfigDict(extra="forbid")

    device_id: str = Field(pattern=ID_PATTERN)
    readings: list[dict[str, Any]] = Field(min_length=1)


@dataclass(frozen=True)
class StoredReading:
    device_id: str
    farm_id: str
    ts: datetime
    soil_moisture_pct: float
    temperature_c: float
    humidity_pct: float
    quality: str = "ok"
    source: str = SOURCE
    received_at: datetime | None = None

    def as_api(self) -> dict[str, Any]:
        return {
            "device_id": self.device_id,
            "farm_id": self.farm_id,
            "ts": iso(self.ts),
            "soil_moisture_pct": self.soil_moisture_pct,
            "temperature_c": self.temperature_c,
            "humidity_pct": self.humidity_pct,
            "quality": self.quality,
            "source": self.source,
            "received_at": iso(self.received_at) if self.received_at else None,
        }


def quality_of(r: ReadingIn) -> str:
    in_band = (
        SUSPECT_TEMP[0] <= r.temperature_c <= SUSPECT_TEMP[1]
        and SUSPECT_PCT[0] <= r.soil_moisture_pct <= SUSPECT_PCT[1]
        and SUSPECT_PCT[0] <= r.humidity_pct <= SUSPECT_PCT[1]
    )
    return "ok" if in_band else "suspect"


def check_ts(ts: datetime, now: datetime) -> str | None:
    """Return a rejection reason, or None when the timestamp is acceptable."""
    if ts.tzinfo is None:
        return "ts must include a timezone"
    ts = ts.astimezone(UTC)
    if ts > now + MAX_FUTURE:
        return "ts is more than 5 minutes in the future"
    if ts < now - MAX_AGE:
        return "ts is older than 7 days"
    return None


class FarmIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    farm_id: str | None = Field(default=None, pattern=ID_PATTERN)
    name: str = Field(min_length=1, max_length=120)
    crop: str = Field(min_length=1, max_length=60)
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    timezone: str = Field(default="Asia/Kolkata", max_length=60)


class DeviceIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    device_id: str | None = Field(default=None, pattern=ID_PATTERN)
    field: str = Field(min_length=1, max_length=60)
    interval_seconds: int = Field(default=60, ge=1, le=3600)
