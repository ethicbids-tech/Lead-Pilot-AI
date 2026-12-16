from __future__ import annotations

import logging
import time
import uuid
from collections import defaultdict
from typing import Any, Callable

from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.config import settings

logger = logging.getLogger("leadpilot.ratelimit")

# In-memory fallback sliding window: { ip: [timestamp, ...] }
_request_log: dict[str, list[float]] = defaultdict(list)
_redis_client: Any = None
_redis_warned = False

RATE_LIMIT_WINDOW = 60  # seconds
RATE_LIMIT_MAX = 10  # requests per window


def set_rate_limit_redis_client(client: Any) -> None:
    """Override the async Redis client (used for multi-instance tests or custom pooling)."""
    global _redis_client
    _redis_client = client


def _get_redis_client() -> Any:
    global _redis_client
    if _redis_client is not None:
        return _redis_client
    if settings.REDIS_URL:
        from app.core.redis_client import create_async_redis_client

        _redis_client = create_async_redis_client(settings.REDIS_URL)
    return _redis_client


async def close_rate_limit_redis_client() -> None:
    """Close the rate-limiter async Redis client cleanly on application shutdown."""
    global _redis_client
    if _redis_client is not None:
        close_fn = getattr(_redis_client, "aclose", None) or getattr(_redis_client, "close", None)
        if close_fn is not None:
            await close_fn()
        _redis_client = None


def _clean_window(ip: str, now: float) -> None:
    cutoff = now - RATE_LIMIT_WINDOW
    _request_log[ip] = [t for t in _request_log[ip] if t > cutoff]


def is_rate_limited(ip: str) -> bool:
    """Synchronous in-memory rate limit check (kept for fallback & unit helpers)."""
    now = time.time()
    _clean_window(ip, now)
    if len(_request_log[ip]) >= RATE_LIMIT_MAX:
        return True
    _request_log[ip].append(now)
    return False


async def is_rate_limited_async(ip: str) -> bool:
    """Distributed Redis sliding-window rate limit check with explicit production failure policy."""
    client = _get_redis_client()
    if client is not None:
        now = time.time()
        cutoff = now - RATE_LIMIT_WINDOW
        key = f"leadpilot:rl:{ip}"
        member = f"{now}:{uuid.uuid4().hex[:8]}"
        try:
            pipe = client.pipeline()
            pipe.zremrangebyscore(key, 0, cutoff)
            pipe.zcard(key)
            pipe.zadd(key, {member: now})
            pipe.expire(key, RATE_LIMIT_WINDOW + 5)
            results = await pipe.execute()
            current_count = int(results[1])
            if current_count >= RATE_LIMIT_MAX:
                await client.zrem(key, member)
                return True
            return False
        except Exception as exc:
            if settings.is_production and settings.REDIS_FAIL_CLOSED_IN_PRODUCTION:
                logger.error("Production Redis rate limiter failed (fail-closed): %s", type(exc).__name__)
                raise RuntimeError("Rate limiter store unavailable") from exc
            global _redis_warned
            if not _redis_warned:
                logger.warning(
                    "Redis rate limiter unavailable; using non-distributed in-memory fallback: %s",
                    type(exc).__name__,
                )
                _redis_warned = True

    return is_rate_limited(ip)


def reset_rate_limits() -> None:
    """Clear in-memory rate limit records (useful for test isolation)."""
    _request_log.clear()


async def auth_rate_limit_middleware(request: Request, call_next: Callable):
    """Rate limit middleware for auth and invitation routes."""
    client_host = request.client.host if request.client else "unknown"
    # Skip during testing unless Redis client override is explicitly active
    if settings.ENVIRONMENT == "testing" or client_host in ("testclient", "test"):
        if _redis_client is None:
            return await call_next(request)

    if (
        request.url.path in ("/api/v1/auth/login", "/api/v1/auth/register", "/api/v1/auth/refresh")
        or "/invites" in request.url.path
        or request.url.path.endswith("/invite")
    ):
        try:
            if await is_rate_limited_async(client_host):
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Too many requests. Please try again later."},
                )
        except RuntimeError:
            return JSONResponse(
                status_code=503,
                content={"detail": "Rate limiter unavailable. Please try again later."},
            )
    return await call_next(request)
