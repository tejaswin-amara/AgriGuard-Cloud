"""Alert rules as pure functions over recent readings. Thresholds are simulated-data heuristics."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from .models import StoredReading, iso

LOW_SOIL_PCT = 20.0
LOW_SOIL_COUNT = 2
HEAT_C = 38.0
HEAT_COUNT = 3
FUNGAL_HUMIDITY = 75.0
FUNGAL_TEMP = (20.0, 30.0)
FUNGAL_COUNT = 3


@dataclass(frozen=True)
class Alert:
    rule: str
    severity: str
    device_id: str
    farm_id: str
    message: str
    value: float
    ts: datetime

    @property
    def alert_id(self) -> str:
        """Deterministic per rule, device and UTC hour: duplicates from two instances collapse."""
        return f"{self.ts.strftime('%Y-%m-%dT%H')}~{self.rule}~{self.device_id}"


def _last(readings: Sequence[StoredReading], n: int) -> list[StoredReading]:
    ordered = sorted(readings, key=lambda r: r.ts)
    return ordered[-n:] if len(ordered) >= n else []


def evaluate(readings: Sequence[StoredReading]) -> list[Alert]:
    """Evaluate all rules for one device. `readings` may be in any order."""
    if not readings:
        return []
    out: list[Alert] = []

    w = _last(readings, LOW_SOIL_COUNT)
    if w and all(r.soil_moisture_pct < LOW_SOIL_PCT for r in w):
        r = w[-1]
        out.append(
            Alert(
                "LOW_SOIL_MOISTURE",
                "warning",
                r.device_id,
                r.farm_id,
                f"Soil moisture {r.soil_moisture_pct:.1f}% below {LOW_SOIL_PCT:.0f}%",
                r.soil_moisture_pct,
                r.ts,
            )
        )

    w = _last(readings, HEAT_COUNT)
    if w and all(r.temperature_c > HEAT_C for r in w):
        r = w[-1]
        out.append(
            Alert(
                "HEAT_STRESS",
                "critical",
                r.device_id,
                r.farm_id,
                f"Temperature {r.temperature_c:.1f} C above {HEAT_C:.0f} C",
                r.temperature_c,
                r.ts,
            )
        )

    w = _last(readings, FUNGAL_COUNT)
    if w and all(
        r.humidity_pct >= FUNGAL_HUMIDITY
        and FUNGAL_TEMP[0] <= r.temperature_c <= FUNGAL_TEMP[1]
        for r in w
    ):
        r = w[-1]
        out.append(
            Alert(
                "FUNGAL_PRESSURE",
                "warning",
                r.device_id,
                r.farm_id,
                f"Humidity {r.humidity_pct:.1f}% at {r.temperature_c:.1f} C favours fungal pressure",
                r.humidity_pct,
                r.ts,
            )
        )
    return out


def offline_alert(
    device_id: str, farm_id: str, last_seen: datetime | None, now: datetime
) -> Alert:
    seen = iso(last_seen) if last_seen else "never"
    return Alert(
        "NODE_OFFLINE",
        "warning",
        device_id,
        farm_id,
        f"No readings since {seen}",
        0.0,
        now,
    )
