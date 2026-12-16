"""Tests for health/readiness proxy-compatible routes and auth rate-limit scoping."""

from __future__ import annotations

import time
import uuid

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.rate_limit import RATE_LIMIT_MAX, reset_rate_limits, set_rate_limit_redis_client
from app.main import app


class _InMemRedisFake:
    def __init__(self) -> None:
        self.zsets: dict[str, dict[str, float]] = {}

    def pipeline(self):
        return _FakePipe(self)

    async def zrem(self, key: str, member: str) -> int:
        return 1 if self.zsets.get(key, {}).pop(member, None) is not None else 0


class _FakePipe:
    def __init__(self, redis: _InMemRedisFake) -> None:
        self.redis = redis
        self.ops: list[tuple] = []

    def zremrangebyscore(self, key: str, min_s: float, max_s: float):
        self.ops.append(("zremrangebyscore", key, min_s, max_s))
        return self

    def zcard(self, key: str):
        self.ops.append(("zcard", key))
        return self

    def zadd(self, key: str, mapping: dict[str, float]):
        self.ops.append(("zadd", key, mapping))
        return self

    def expire(self, key: str, ttl: int):
        self.ops.append(("expire", key, ttl))
        return self

    async def execute(self) -> list[int]:
        out: list[int] = []
        for op in self.ops:
            if op[0] == "zremrangebyscore":
                _, k, lo, hi = op
                z = self.redis.zsets.setdefault(k, {})
                rm = [m for m, s in z.items() if lo <= s <= hi]
                for m in rm:
                    del z[m]
                out.append(len(rm))
            elif op[0] == "zcard":
                out.append(len(self.redis.zsets.get(op[1], {})))
            elif op[0] == "zadd":
                self.redis.zsets.setdefault(op[1], {}).update(op[2])
                out.append(len(op[2]))
            elif op[0] == "expire":
                out.append(1)
        return out


@pytest.mark.asyncio
async def test_health_and_ready_root_and_api_v1_aliases(async_client: AsyncClient) -> None:
    for path in ("/health", "/api/v1/health"):
        resp = await async_client.get(path)
        assert resp.status_code == 200, path
        data = resp.json()
        assert data["status"] == "ok"

    for path in ("/ready", "/api/v1/ready"):
        resp = await async_client.get(path)
        assert resp.status_code == 200, path
        data = resp.json()
        assert data["status"] == "ready"
        assert data["database"] == "connected"


@pytest.mark.asyncio
async def test_auth_me_does_not_consume_login_rate_limit(async_client: AsyncClient) -> None:
    reset_rate_limits()
    set_rate_limit_redis_client(_InMemRedisFake())
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app, client=("198.51.100.42", 12345)),
            base_url="http://test-proxy",
        ) as client:
            for _ in range(RATE_LIMIT_MAX + 5):
                r = await client.get("/api/v1/auth/me")
                assert r.status_code == 401
    finally:
        set_rate_limit_redis_client(None)
        reset_rate_limits()
