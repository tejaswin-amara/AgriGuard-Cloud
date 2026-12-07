from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

router = APIRouter(tags=["Health"])


def _body(request: Request) -> dict:
    ok = request.app.state.repo.ping()
    s = request.app.state.settings
    return {
        "status": "healthy" if ok else "degraded",
        "service": s.service_name,
        "version": s.service_version,
        "checks": {"storage": "ok" if ok else "error"},
    }


@router.get("/health", summary="Liveness (ALB target health check)")
def health(request: Request) -> dict:
    """Always 200 while the process serves requests. A shared dependency outage must not drain every target."""
    return _body(request)


@router.get(
    "/health/ready", summary="Readiness incl. storage (for monitoring, not for the ALB)"
)
def ready(request: Request) -> JSONResponse:
    body = _body(request)
    return JSONResponse(body, status_code=200 if body["status"] == "healthy" else 503)
