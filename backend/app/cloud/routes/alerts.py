from __future__ import annotations

from datetime import timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request, Response

from ..alerts import offline_alert
from ..deps import ApiError, repo_of, require_admin, settings_of
from ..models import parse_iso, utcnow

router = APIRouter(tags=["Alerts"])


@router.get("/farms/{farm_id}/alerts")
def list_alerts(
    farm_id: str,
    request: Request,
    status: Literal["open", "all"] = "open",
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> dict:
    repo = repo_of(request)
    if not repo.get_farm(farm_id):
        raise ApiError(404, "FARM_NOT_FOUND", f"farm {farm_id} not found")
    return {"farm_id": farm_id, "alerts": repo.list_alerts(farm_id, status, limit)}


@router.post("/farms/{farm_id}/alerts/{alert_id}/ack", status_code=204)
def ack_alert(farm_id: str, alert_id: str, request: Request) -> Response:
    if not repo_of(request).ack_alert(farm_id, alert_id):
        raise ApiError(404, "ALERT_NOT_FOUND", "alert not found")
    return Response(status_code=204)


@router.post(
    "/internal/check-offline", dependencies=[Depends(require_admin)], tags=["Internal"]
)
def check_offline(request: Request) -> dict:
    """Called by a schedule (EventBridge Scheduler or cron). Creates at most one alert per device per hour."""
    repo = repo_of(request)
    mult = settings_of(request).node_offline_multiplier
    now = utcnow()
    checked = offline = created = 0
    for farm in repo.list_farms():
        for d in repo.list_devices(farm["farm_id"]):
            checked += 1
            last = parse_iso(d["last_seen"]) if d.get("last_seen") else None
            limit = timedelta(seconds=mult * int(d.get("interval_seconds", 60)))
            if last is None or now - last > limit:
                offline += 1
                created += repo.put_alert(
                    offline_alert(d["device_id"], farm["farm_id"], last, now)
                )
    return {"checked": checked, "offline": offline, "alerts_created": created}
