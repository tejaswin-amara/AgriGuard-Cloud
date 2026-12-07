"""Shared dependencies and the API error type."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import Header, Request

from .repositories.base import Repository
from .security import verify_admin
from .settings import CloudSettings


class ApiError(Exception):
    def __init__(
        self, status: int, code: str, message: str, details: Any = None
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.details = details


def repo_of(request: Request) -> Repository:
    return request.app.state.repo


def settings_of(request: Request) -> CloudSettings:
    return request.app.state.settings


def require_admin(
    request: Request, x_admin_token: Annotated[str | None, Header()] = None
) -> None:
    if not verify_admin(x_admin_token, settings_of(request).admin_token):
        raise ApiError(401, "ADMIN_REQUIRED", "valid X-Admin-Token required")
