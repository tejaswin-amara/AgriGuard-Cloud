from __future__ import annotations

import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, Request

from ..deps import ApiError, repo_of, require_admin, settings_of
from ..models import DeviceIn, FarmIn, iso, parse_iso, utcnow
from ..security import generate_device_key, hash_key

router = APIRouter(tags=["Farms and devices"])


@router.post("/farms", status_code=201, dependencies=[Depends(require_admin)])
def create_farm(body: FarmIn, request: Request) -> dict:
    repo = repo_of(request)
    farm_id = body.farm_id or "f" + secrets.token_hex(4)
    if repo.get_farm(farm_id):
        raise ApiError(409, "FARM_EXISTS", f"farm {farm_id} already exists")
    farm = {
        **body.model_dump(exclude={"farm_id"}),
        "farm_id": farm_id,
        "created_at": iso(utcnow()),
    }
    repo.put_farm(farm)
    return farm


@router.get("/farms")
def list_farms(request: Request) -> dict:
    farms = sorted(repo_of(request).list_farms(), key=lambda f: f["farm_id"])
    return {"farms": farms}


@router.post(
    "/farms/{farm_id}/devices", status_code=201, dependencies=[Depends(require_admin)]
)
def register_device(farm_id: str, body: DeviceIn, request: Request) -> dict:
    repo = repo_of(request)
    if not repo.get_farm(farm_id):
        raise ApiError(404, "FARM_NOT_FOUND", f"farm {farm_id} not found")
    device_id = body.device_id or "d" + secrets.token_hex(4)
    if repo.get_device(device_id):
        raise ApiError(409, "DEVICE_EXISTS", f"device {device_id} already exists")
    key = generate_device_key()
    repo.put_device(
        {
            "device_id": device_id,
            "farm_id": farm_id,
            "field": body.field,
            "interval_seconds": body.interval_seconds,
            "key_hash": hash_key(key),
            "created_at": iso(utcnow()),
        }
    )
    # The key is shown once and never stored in clear text.
    return {
        "device_id": device_id,
        "farm_id": farm_id,
        "field": body.field,
        "interval_seconds": body.interval_seconds,
        "api_key": key,
    }


def device_status(device: dict, multiplier: int) -> str:
    last = device.get("last_seen")
    if not last:
        return "unknown"
    limit = timedelta(seconds=multiplier * int(device.get("interval_seconds", 60)))
    return "online" if utcnow() - parse_iso(last) <= limit else "offline"


@router.get("/farms/{farm_id}/devices")
def list_devices(farm_id: str, request: Request) -> dict:
    repo = repo_of(request)
    if not repo.get_farm(farm_id):
        raise ApiError(404, "FARM_NOT_FOUND", f"farm {farm_id} not found")
    mult = settings_of(request).node_offline_multiplier
    devices = []
    for d in sorted(repo.list_devices(farm_id), key=lambda x: x["device_id"]):
        devices.append(
            {
                k: d.get(k)
                for k in (
                    "device_id",
                    "farm_id",
                    "field",
                    "interval_seconds",
                    "last_seen",
                )
            }
            | {"status": device_status(d, mult)}
        )
    return {"farm_id": farm_id, "devices": devices}
