"""Device keys, admin token check, in-process caches and rate limiting (stdlib only)."""

from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from collections import defaultdict, deque
from collections.abc import Callable
from typing import Any


def generate_device_key() -> str:
    return "agk_" + secrets.token_urlsafe(32)


def hash_key(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def verify_key(key: str, key_hash: str) -> bool:
    return hmac.compare_digest(hash_key(key), key_hash)


def verify_admin(token: str | None, expected: str) -> bool:
    """Fail closed: an empty configured token disables the admin endpoints."""
    if not expected or not token:
        return False
    return hmac.compare_digest(token.encode("utf-8"), expected.encode("utf-8"))


class TTLCache:
    def __init__(self, ttl_seconds: float, clock: Callable[[], float] = time.monotonic):
        self._ttl = ttl_seconds
        self._clock = clock
        self._data: dict[str, tuple[float, Any]] = {}

    def get(self, key: str) -> Any | None:
        item = self._data.get(key)
        if item is None:
            return None
        expires, value = item
        if self._clock() >= expires:
            self._data.pop(key, None)
            return None
        return value

    def set(self, key: str, value: Any) -> None:
        self._data[key] = (self._clock() + self._ttl, value)

    def invalidate(self, key: str) -> None:
        self._data.pop(key, None)


class RateLimiter:
    """Sliding one-minute window per key. In-process: each instance enforces its own limit."""

    def __init__(
        self, max_per_minute: int, clock: Callable[[], float] = time.monotonic
    ):
        self._max = max_per_minute
        self._clock = clock
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str) -> bool:
        now = self._clock()
        q = self._hits[key]
        while q and now - q[0] >= 60:
            q.popleft()
        if len(q) >= self._max:
            return False
        q.append(now)
        return True
