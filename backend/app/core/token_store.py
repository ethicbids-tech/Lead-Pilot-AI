"""Token revocation & refresh-rotation store (Redis-backed with in-memory fallback)."""

from __future__ import annotations

import logging
import time
from typing import Any

from app.core.config import settings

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
        import redis.asyncio as aioredis

        _redis_client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    return _redis_client


def _prune_expired(now: float) -> None:
    expired = [k for k, exp in _revoked_tokens.items() if exp <= now]
    for k in expired:
        del _revoked_tokens[k]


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
            global _redis_warned
            if not _redis_warned:
                logger.warning("Redis token revocation fallback to memory: %s", type(exc).__name__)
                _redis_warned = True

    _prune_expired(now)
    _revoked_tokens[jti] = now + ttl


async def is_token_revoked(jti: str | None) -> bool:
    """Return True if the JWT ID (`jti`) has been revoked or rotated."""
    if not jti:
        return False
    client = _get_redis_client()
    if client is not None:
        try:
            val = await client.get(f"leadpilot:revoked:{jti}")
            if val is not None:
                return True
        except Exception:
            pass

    now = time.time()
    _prune_expired(now)
    return jti in _revoked_tokens


def reset_revoked_tokens() -> None:
    """Clear in-memory revoked tokens (test isolation)."""
    _revoked_tokens.clear()
