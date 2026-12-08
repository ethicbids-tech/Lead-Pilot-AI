from __future__ import annotations

import time
from collections import defaultdict
from typing import Callable

from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.config import settings

# Simple in-memory sliding window rate limiter
# { ip: [timestamp, ...] }
_request_log: dict[str, list[float]] = defaultdict(list)

RATE_LIMIT_WINDOW = 60  # seconds
RATE_LIMIT_MAX = 10  # requests per window


def _clean_window(ip: str, now: float) -> None:
    cutoff = now - RATE_LIMIT_WINDOW
    _request_log[ip] = [t for t in _request_log[ip] if t > cutoff]


def is_rate_limited(ip: str) -> bool:
    now = time.time()
    _clean_window(ip, now)
    if len(_request_log[ip]) >= RATE_LIMIT_MAX:
        return True
    _request_log[ip].append(now)
    return False


def reset_rate_limits() -> None:
    """Clear in-memory rate limit records (useful for test isolation)."""
    _request_log.clear()


async def auth_rate_limit_middleware(request: Request, call_next: Callable):
    """Rate limit middleware for auth routes."""
    client_host = request.client.host if request.client else "unknown"
    # Skip during testing
    if settings.ENVIRONMENT == "testing" or client_host in ("testclient", "test"):
        return await call_next(request)

    if (
        request.url.path.startswith("/api/v1/auth")
        or "/invites" in request.url.path
        or request.url.path.endswith("/invite")
    ):
        if is_rate_limited(client_host):
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Please try again later."},
            )
    return await call_next(request)

