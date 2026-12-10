"""Token revocation & atomic refresh-rotation store (Redis-backed with explicit failure policy)."""

from __future__ import annotations

import logging
import time
from typing import Any

from app.core.config import settings
from app.core.exceptions import AuthenticationError

logger = logging.getLogger("leadpilot.security")

# { jti: expires_at_unix_ts }
_revoked_tokens: dict[str, float] = {}
_redis_client: Any = None
_redis_warned = False


def set_revocation_redis_client(client: Any) -> None:
    """Override the async Redis client (used for tests or custom pooling)."""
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


async def close_revocation_redis_client() -> None:
    """Close the async Redis client cleanly on application shutdown."""
    global _redis_client
    if _redis_client is not None:
        close_fn = getattr(_redis_client, "aclose", None) or getattr(_redis_client, "close", None)
        if close_fn is not None:
            await close_fn()
        _redis_client = None


def _prune_expired(now: float) -> None:
    expired = [k for k, exp in _revoked_tokens.items() if exp <= now]
    for k in expired:
        del _revoked_tokens[k]


def _handle_redis_error(exc: Exception, operation: str) -> None:
    global _redis_warned
    if settings.is_production and settings.REDIS_FAIL_CLOSED_IN_PRODUCTION:
        logger.error("Production Redis %s failed (fail-closed): %s", operation, type(exc).__name__)
        raise AuthenticationError("Session security store unavailable")
    if not _redis_warned:
        logger.warning(
            "Redis %s unavailable; using non-distributed in-memory fallback: %s",
            operation,
            type(exc).__name__,
        )
        _redis_warned = True


async def revoke_token(jti: str | None, exp_ts: int | float | None = None) -> None:
    """Mark a JWT ID (`jti`) as revoked until its expiration time."""
    if not jti:
        return
    now = time.time()
    ttl = max(int((exp_ts or (now + 86400 * 7)) - now), 60)

    client = _get_redis_client()
    if client is not None:
        try:
            await client.setex(f"leadpilot:revoked:{jti}", ttl, "1")
            return
        except Exception as exc:
            _handle_redis_error(exc, "revoke_token")

    _prune_expired(now)
    _revoked_tokens[jti] = now + ttl


async def consume_refresh_token(jti: str | None, exp_ts: int | float | None = None) -> bool:
    """Atomically consume a refresh token `jti` (returns True once, False on replay/revocation)."""
    if not jti:
        return False
    now = time.time()
    ttl = max(int((exp_ts or (now + 86400 * 7)) - now), 60)

    client = _get_redis_client()
    if client is not None:
        try:
            acquired = await client.set(f"leadpilot:revoked:{jti}", "1", ex=ttl, nx=True)
            return bool(acquired)
        except Exception as exc:
            _handle_redis_error(exc, "consume_refresh_token")

    # Single-event-loop atomic check-and-set (no await between check and write)
    _prune_expired(now)
    if jti in _revoked_tokens:
        return False
    _revoked_tokens[jti] = now + ttl
    return True


async def is_token_revoked(jti: str | None) -> bool:
    """Return True if the JWT ID (`jti`) has been revoked or rotated."""
    if not jti:
        return False
    client = _get_redis_client()
    if client is not None:
        try:
            val = await client.get(f"leadpilot:revoked:{jti}")
            return val is not None
        except Exception as exc:
            _handle_redis_error(exc, "is_token_revoked")

    now = time.time()
    _prune_expired(now)
    return jti in _revoked_tokens


def reset_revoked_tokens() -> None:
    """Clear in-memory revoked tokens (test isolation)."""
    _revoked_tokens.clear()
