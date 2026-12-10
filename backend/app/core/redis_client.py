"""Shared async Redis client factory with TLS verification and bounded timeouts."""

from __future__ import annotations

from typing import Any

import redis.asyncio as aioredis

from app.core.config import settings


def create_async_redis_client(url: str) -> aioredis.Redis:
    """Create an async Redis client with bounded timeouts and TLS cert verification."""
    kwargs: dict[str, Any] = {
        "decode_responses": True,
        "socket_connect_timeout": settings.REDIS_CONNECT_TIMEOUT,
        "socket_timeout": settings.REDIS_SOCKET_TIMEOUT,
        "health_check_interval": 30,
        "retry_on_timeout": True,
    }
    if url.startswith("rediss://"):
        kwargs["ssl_cert_reqs"] = "required"
    return aioredis.from_url(url, **kwargs)
