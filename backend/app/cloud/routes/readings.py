from __future__ import annotations

from collections import defaultdict
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Query, Request

from ..deps import ApiError, repo_of, settings_of
from ..models import iso, utcnow
from .farms import device_status

router = APIRouter(tags=["Readings"])
MAX_RANGE = timedelta(days=31)
FARM_RAW_CAP = 5000
BUCKET = {"1m": 60, "5m": 300, "1h": 3600}


def _window(frm: datetime | None, to: datetime | None) -> tuple[datetime, datetime]:
    def aware(d: datetime) -> datetime:
        return d.replace(tzinfo=UTC) if d.tzinfo is None else d.astimezone(UTC)

    end = aware(to) if to else utcnow()
    start = aware(frm) if frm else end - timedelta(hours=24)
    if start > end:
        raise ApiError(400, "BAD_RANGE", "from must not be after to")
    if end - start > MAX_RANGE:
        raise ApiError(400, "RANGE_TOO_LARGE", "range must not exceed 31 days")
    return start, end


@router.get("/farms/{farm_id}/latest", summary="Latest reading per device")
def latest(farm_id: str, request: Request) -> dict:
    repo = repo_of(request)
    if not repo.get_farm(farm_id):
        raise ApiError(404, "FARM_NOT_FOUND", f"farm {farm_id} not found")
    devices = sorted(repo.list_devices(farm_id), key=lambda d: d["device_id"])
    by_id = {r.device_id: r for r in repo.get_latest([d["device_id"] for d in devices])}
    mult = settings_of(request).node_offline_multiplier
    return {
        "farm_id": farm_id,
        "devices": [
            {
                "device_id": d["device_id"],
                "field": d.get("field"),
                "last_seen": d.get("last_seen"),
                "status": device_status(d, mult),
                "reading": by_id[d["device_id"]].as_api()
                if d["device_id"] in by_id
                else None,
            }
            for d in devices
        ],
    }


@router.get(
    "/devices/{device_id}/readings", summary="Readings for one device (oldest first)"
)
def device_readings(
    device_id: str,
    request: Request,
    from_: Annotated[datetime | None, Query(alias="from")] = None,
    to: datetime | None = None,
    limit: Annotated[int, Query(ge=1, le=2000)] = 500,
) -> dict:
    repo = repo_of(request)
    if not repo.get_device(device_id):
        raise ApiError(404, "DEVICE_NOT_FOUND", f"device {device_id} not found")
    start, end = _window(from_, to)
    rows = repo.range(device_id, start, end, limit)
    return {
        "device_id": device_id,
        "from": iso(start),
        "to": iso(end),
        "count": len(rows),
        "readings": [r.as_api() for r in rows],
    }


@router.get("/farms/{farm_id}/readings", summary="Farm-wide averages per time bucket")
def farm_readings(
    farm_id: str,
    request: Request,
    from_: Annotated[datetime | None, Query(alias="from")] = None,
    to: datetime | None = None,
    interval: Literal["1m", "5m", "1h"] = "5m",
) -> dict:
    repo = repo_of(request)
    if not repo.get_farm(farm_id):
        raise ApiError(404, "FARM_NOT_FOUND", f"farm {farm_id} not found")
    start, end = _window(from_, to)
    rows = repo.farm_range(farm_id, start, end, FARM_RAW_CAP)
    size = BUCKET[interval]
    groups: dict[int, list] = defaultdict(list)
    for r in rows:
        groups[int(r.ts.timestamp()) // size * size].append(r)
    buckets = []
    for b in sorted(groups):
        g = groups[b]
        n = len(g)
        buckets.append(
            {
                "ts": iso(datetime.fromtimestamp(b, UTC)),
                "soil_moisture_pct": round(sum(x.soil_moisture_pct for x in g) / n, 2),
                "temperature_c": round(sum(x.temperature_c for x in g) / n, 2),
                "humidity_pct": round(sum(x.humidity_pct for x in g) / n, 2),
                "n": n,
            }
        )
    return {
        "farm_id": farm_id,
        "interval": interval,
        "source": "simulated",
        "truncated": len(rows) >= FARM_RAW_CAP,
        "buckets": buckets,
    }
