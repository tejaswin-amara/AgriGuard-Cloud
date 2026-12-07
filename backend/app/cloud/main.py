"""Cloud monitoring API. Run: uvicorn app.cloud.main:create_app --factory"""

from __future__ import annotations

import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .deps import ApiError
from .observability import configure_logging, emit_metrics, request_id_var
from .repositories.base import Repository
from .repositories.dynamodb import DynamoRepository
from .repositories.memory import MemoryRepository
from .routes import alerts, farms, health, ingest, readings
from .security import RateLimiter, TTLCache
from .settings import CloudSettings, get_settings

log = logging.getLogger("agri.http")


def _error(status: int, code: str, message: str, details=None) -> JSONResponse:
    body = {
        "error": {"code": code, "message": message, "request_id": request_id_var.get()}
    }
    if details is not None:
        body["error"]["details"] = details
    return JSONResponse(body, status_code=status)


def create_app(
    settings: CloudSettings | None = None, repo: Repository | None = None
) -> FastAPI:
    s = settings or get_settings()
    configure_logging(s.log_format)
    app = FastAPI(
        title="AgriGuard Cloud Monitoring API",
        version=s.service_version,
        description="Simulated sensor ingestion, history and alerts. All readings are simulated.",
        openapi_url=f"{s.api_v1_prefix}/openapi.json",
    )
    app.state.settings = s
    app.state.repo = repo or (
        MemoryRepository() if s.storage_backend == "memory" else DynamoRepository(s)
    )
    app.state.device_cache = TTLCache(s.device_cache_seconds)
    app.state.limiter = RateLimiter(s.ingest_rate_per_minute)

    if s.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=s.cors_origins,
            allow_methods=["GET", "POST"],
            allow_headers=[
                "Content-Type",
                "X-Device-Key",
                "X-Admin-Token",
                "X-Request-ID",
            ],
        )

    @app.middleware("http")
    async def request_context(request: Request, call_next):
        rid = request.headers.get("x-request-id") or uuid.uuid4().hex
        token = request_id_var.set(rid)
        t0 = time.perf_counter()
        try:
            length = request.headers.get("content-length")
            if length and length.isdigit() and int(length) > s.ingest_max_body_bytes:
                return _error(
                    413,
                    "BODY_TOO_LARGE",
                    f"body exceeds {s.ingest_max_body_bytes} bytes",
                )
            response = await call_next(request)
            response.headers["X-Request-ID"] = rid
            log.info(
                "request",
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "status": response.status_code,
                    "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
                },
            )
            return response
        finally:
            request_id_var.reset(token)

    @app.exception_handler(ApiError)
    async def api_error(_: Request, exc: ApiError) -> JSONResponse:
        return _error(exc.status, exc.code, exc.message, exc.details)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        first = exc.errors()[0]
        return _error(
            422,
            "VALIDATION_ERROR",
            f"{'.'.join(str(p) for p in first['loc'])}: {first['msg']}",
        )

    @app.exception_handler(Exception)
    async def unhandled(_: Request, exc: Exception) -> JSONResponse:
        log.exception("unhandled error")
        emit_metrics(
            s.emf_namespace, s.service_name, {"ProcessingErrors": (1, "Count")}
        )
        return _error(500, "INTERNAL_ERROR", "internal error")

    for r in (
        health.router,
        farms.router,
        ingest.router,
        readings.router,
        alerts.router,
    ):
        app.include_router(r, prefix=s.api_v1_prefix)
    return app
