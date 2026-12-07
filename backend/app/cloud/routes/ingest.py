from __future__ import annotations

import logging
import time
from typing import Annotated

from fastapi import APIRouter, Header, Request
from pydantic import BaseModel, ValidationError

from ..alerts import evaluate
from ..deps import ApiError, repo_of, settings_of
from ..models import (
    IngestRequest,
    ReadingIn,
    StoredReading,
    check_ts,
    quality_of,
    utcnow,
)
from ..observability import emit_metrics
from ..security import verify_key

log = logging.getLogger("agri.ingest")
router = APIRouter(tags=["Ingestion"])


class Rejected(BaseModel):
    index: int
    reason: str


class IngestResponse(BaseModel):
    accepted: int
    rejected: list[Rejected]


def _reason(e: ValidationError) -> str:
    first = e.errors()[0]
    return f"{'.'.join(str(p) for p in first['loc'])}: {first['msg']}"


def _authenticate(request: Request, device_id: str, key: str | None) -> dict:
    st = request.app.state
    if not key:
        raise ApiError(401, "INVALID_DEVICE_KEY", "invalid device credentials")
    for _ in (0, 1):
        cached = st.device_cache.get(device_id)
        device = cached or st.repo.get_device(device_id)
        if device and verify_key(key, device["key_hash"]):
            st.device_cache.set(device_id, device)
            return device
        if cached is None:
            break
        st.device_cache.invalidate(device_id)  # key may have been rotated: re-read once
    raise ApiError(401, "INVALID_DEVICE_KEY", "invalid device credentials")


@router.post(
    "/ingest/readings",
    status_code=202,
    response_model=IngestResponse,
    summary="Batch ingest (<= 100)",
)
def ingest(
    request: Request,
    body: IngestRequest,
    x_device_key: Annotated[str | None, Header()] = None,
) -> IngestResponse:
    t0 = time.perf_counter()
    s = settings_of(request)
    ns, svc = s.emf_namespace, s.service_name
    if len(body.readings) > s.ingest_max_batch:
        raise ApiError(
            413, "BATCH_TOO_LARGE", f"at most {s.ingest_max_batch} readings per request"
        )
    device = _authenticate(request, body.device_id, x_device_key)
    if not request.app.state.limiter.allow(body.device_id):
        raise ApiError(429, "RATE_LIMITED", "too many requests for this device")

    now = utcnow()
    accepted: list[StoredReading] = []
    rejected: list[Rejected] = []
    for i, raw in enumerate(body.readings):
        try:
            item = ReadingIn.model_validate(raw)
        except ValidationError as e:
            rejected.append(Rejected(index=i, reason=_reason(e)))
            continue
        why = check_ts(item.ts, now)
        if why:
            rejected.append(Rejected(index=i, reason=why))
            continue
        accepted.append(
            StoredReading(
                device_id=body.device_id,
                farm_id=device["farm_id"],
                ts=item.ts.astimezone(now.tzinfo),
                soil_moisture_pct=item.soil_moisture_pct,
                temperature_c=item.temperature_c,
                humidity_pct=item.humidity_pct,
                quality=quality_of(item),
                received_at=now,
            )
        )
    if not accepted:
        emit_metrics(ns, svc, {"ValidationRejects": (len(rejected), "Count")})
        raise ApiError(
            422,
            "VALIDATION_ERROR",
            "no valid readings in request",
            [r.model_dump() for r in rejected],
        )

    repo = repo_of(request)
    newest = max(r.ts for r in accepted)
    try:
        repo.put_readings(accepted, s.readings_ttl_days)
        repo.touch_device(body.device_id, newest)
        created = sum(
            repo.put_alert(a) for a in evaluate(repo.recent(body.device_id, 10, newest))
        )
    except Exception:
        log.exception("ingest storage failure", extra={"device_id": body.device_id})
        emit_metrics(
            ns,
            svc,
            {
                "ProcessingErrors": (1, "Count"),
                "DynamoDBWriteFailures": (1, "Count"),
                "ValidationRejects": (len(rejected), "Count"),
            },
        )
        raise ApiError(
            503, "STORAGE_UNAVAILABLE", "storage temporarily unavailable"
        ) from None

    emit_metrics(
        ns,
        svc,
        {
            "ReadingsIngested": (len(accepted), "Count"),
            "ValidationRejects": (len(rejected), "Count"),
            "ProcessingErrors": (0, "Count"),
            "AlertsCreated": (created, "Count"),
            "IngestLatencyMs": ((time.perf_counter() - t0) * 1000, "Milliseconds"),
        },
    )
    return IngestResponse(accepted=len(accepted), rejected=rejected)
