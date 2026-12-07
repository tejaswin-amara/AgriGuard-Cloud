"""In-memory repository with the same observable behaviour as the DynamoDB one."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from ..alerts import Alert
from ..models import StoredReading, iso, utcnow


class MemoryRepository:
    def __init__(self) -> None:
        self.farms: dict[str, dict] = {}
        self.devices: dict[str, dict] = {}
        self.readings: dict[tuple[str, datetime], StoredReading] = {}
        self.latest: dict[str, StoredReading] = {}
        self.alerts: dict[tuple[str, str], dict] = {}
        self.healthy = True

    def ping(self) -> bool:
        return self.healthy

    def put_farm(self, farm: dict) -> None:
        self.farms[farm["farm_id"]] = dict(farm)

    def get_farm(self, farm_id: str) -> dict | None:
        f = self.farms.get(farm_id)
        return dict(f) if f else None

    def list_farms(self) -> list[dict]:
        return [dict(f) for f in self.farms.values()]

    def put_device(self, device: dict) -> None:
        self.devices[device["device_id"]] = dict(device)

    def get_device(self, device_id: str) -> dict | None:
        d = self.devices.get(device_id)
        return dict(d) if d else None

    def list_devices(self, farm_id: str) -> list[dict]:
        return [dict(d) for d in self.devices.values() if d["farm_id"] == farm_id]

    def touch_device(self, device_id: str, ts: datetime) -> None:
        d = self.devices.get(device_id)
        if d and (not d.get("last_seen") or d["last_seen"] < iso(ts)):
            d["last_seen"] = iso(ts)

    def put_readings(self, readings: Sequence[StoredReading], ttl_days: int) -> None:
        if not self.healthy:
            raise RuntimeError("storage unavailable")
        for r in readings:
            self.readings[(r.device_id, r.ts)] = r
            cur = self.latest.get(r.device_id)
            if cur is None or cur.ts <= r.ts:
                self.latest[r.device_id] = r

    def get_latest(self, device_ids: Sequence[str]) -> list[StoredReading]:
        return [self.latest[d] for d in device_ids if d in self.latest]

    def range(
        self, device_id: str, start: datetime, end: datetime, limit: int
    ) -> list[StoredReading]:
        rows = sorted(
            (
                r
                for (d, _), r in self.readings.items()
                if d == device_id and start <= r.ts <= end
            ),
            key=lambda r: r.ts,
        )
        return rows[:limit]

    def farm_range(
        self, farm_id: str, start: datetime, end: datetime, limit: int
    ) -> list[StoredReading]:
        rows = sorted(
            (
                r
                for r in self.readings.values()
                if r.farm_id == farm_id and start <= r.ts <= end
            ),
            key=lambda r: r.ts,
        )
        return rows[:limit]

    def recent(self, device_id: str, n: int, upto: datetime) -> list[StoredReading]:
        rows = sorted(
            (
                r
                for (d, _), r in self.readings.items()
                if d == device_id and r.ts <= upto
            ),
            key=lambda r: r.ts,
        )
        return rows[-n:]

    def put_alert(self, alert: Alert) -> bool:
        key = (alert.farm_id, alert.alert_id)
        if key in self.alerts:
            return False
        self.alerts[key] = {
            "farm_id": alert.farm_id,
            "alert_id": alert.alert_id,
            "rule": alert.rule,
            "severity": alert.severity,
            "device_id": alert.device_id,
            "message": alert.message,
            "value": alert.value,
            "ts": iso(alert.ts),
            "acknowledged": False,
            "created_at": iso(utcnow()),
        }
        return True

    def list_alerts(self, farm_id: str, status: str, limit: int) -> list[dict]:
        rows = [
            a
            for (f, _), a in self.alerts.items()
            if f == farm_id and (status == "all" or not a["acknowledged"])
        ]
        rows.sort(key=lambda a: a["alert_id"], reverse=True)
        return [dict(a) for a in rows[:limit]]

    def ack_alert(self, farm_id: str, alert_id: str) -> bool:
        a = self.alerts.get((farm_id, alert_id))
        if not a:
            return False
        a["acknowledged"] = True
        a["acknowledged_at"] = iso(utcnow())
        return True
