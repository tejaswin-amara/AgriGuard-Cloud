"""JSON logging with request ids and CloudWatch Embedded Metric Format (EMF), stdlib only."""

from __future__ import annotations

import json
import logging
import sys
import time
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

request_id_var: ContextVar[str] = ContextVar("request_id", default="-")

_STD = set(logging.LogRecord("", 0, "", 0, "", (), None).__dict__) | {
    "message",
    "asctime",
}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        out: dict[str, Any] = {
            "ts": datetime.fromtimestamp(record.created, UTC).strftime(
                "%Y-%m-%dT%H:%M:%S.%f"
            )[:-3]
            + "Z",
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
            "request_id": request_id_var.get(),
        }
        for k, v in record.__dict__.items():
            if k not in _STD and not k.startswith("_"):
                out[k] = v
        if record.exc_info:
            out["exc"] = self.formatException(record.exc_info)
        return json.dumps(out, default=str)


def configure_logging(fmt: str = "json", level: int = logging.INFO) -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        JsonFormatter()
        if fmt == "json"
        else logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    )
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level)


def emf_record(
    namespace: str,
    dimensions: dict[str, str],
    metrics: dict[str, tuple[float, str]],
    properties: dict[str, Any] | None = None,
    now_ms: int | None = None,
) -> dict[str, Any]:
    """Build one EMF log object. `metrics` maps name -> (value, unit)."""
    record: dict[str, Any] = {
        "_aws": {
            "Timestamp": now_ms if now_ms is not None else int(time.time() * 1000),
            "CloudWatchMetrics": [
                {
                    "Namespace": namespace,
                    "Dimensions": [list(dimensions)],
                    "Metrics": [
                        {"Name": n, "Unit": u} for n, (_, u) in metrics.items()
                    ],
                }
            ],
        }
    }
    record.update(dimensions)
    record.update({n: v for n, (v, _) in metrics.items()})
    if properties:
        record.update(properties)
    return record


def emit_metrics(
    namespace: str,
    service: str,
    metrics: dict[str, tuple[float, str]],
    **properties: Any,
) -> None:
    """Write an EMF line to stdout; the awslogs driver or CloudWatch agent ships it."""
    sys.stdout.write(
        json.dumps(
            emf_record(namespace, {"Service": service}, metrics, properties or None)
        )
        + "\n"
    )
    sys.stdout.flush()
