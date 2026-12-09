"""Phase 10 security hardening tests: HttpOnly cookies, CSRF, refresh rotation, revocation, and Redis rate limiting."""

from __future__ import annotations

import time
import uuid

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.rate_limit import (
    RATE_LIMIT_MAX,
    reset_rate_limits,
    set_rate_limit_redis_client,
)
from app.core.token_store import (
    reset_revoked_tokens,
    set_revocation_redis_client,
)
from app.main import app


class _SharedFakeRedis:
    """Minimal async Redis fake supporting sorted sets & KV TTLs across multiple app instances."""

    def __init__(self) -> None:
        self.zsets: dict[str, dict[str, float]] = {}
        self.kv: dict[str, tuple[str, float]] = {}

    async def setex(self, key: str, ttl: int, value: str) -> bool:
        self.kv[key] = (value, time.time() + ttl)
        return True

    async def get(self, key: str) -> str | None:
        entry = self.kv.get(key)
        if not entry:
            return None
        val, exp = entry
        if exp <= time.time():
            del self.kv[key]
            return None
        return val

    def pipeline(self) -> _FakePipeline:
        return _FakePipeline(self)

    async def zrem(self, key: str, member: str) -> int:
        z = self.zsets.get(key, {})
        return 1 if z.pop(member, None) is not None else 0


class _FakePipeline:
    def __init__(self, redis: _SharedFakeRedis) -> None:
        self.redis = redis
        self.ops: list[tuple] = []

    def zremrangebyscore(self, key: str, min_s: float, max_s: float) -> _FakePipeline:
        self.ops.append(("zremrangebyscore", key, min_s, max_s))
        return self

    def zcard(self, key: str) -> _FakePipeline:
        self.ops.append(("zcard", key))
        return self

    def zadd(self, key: str, mapping: dict[str, float]) -> _FakePipeline:
        self.ops.append(("zadd", key, mapping))
        return self

    def expire(self, key: str, ttl: int) -> _FakePipeline:
        self.ops.append(("expire", key, ttl))
        return self

    async def execute(self) -> list[int]:
        results: list[int] = []
        for op in self.ops:
            kind = op[0]
            if kind == "zremrangebyscore":
                _, key, min_s, max_s = op
                z = self.redis.zsets.setdefault(key, {})
                to_del = [m for m, s in z.items() if min_s <= s <= max_s]
                for m in to_del:
                    del z[m]
                results.append(len(to_del))
            elif kind == "zcard":
                _, key = op
                results.append(len(self.redis.zsets.get(key, {})))
            elif kind == "zadd":
                _, key, mapping = op
                z = self.redis.zsets.setdefault(key, {})
                z.update(mapping)
                results.append(len(mapping))
            elif kind == "expire":
                results.append(1)
        return results


class _FailingRedis:
    async def setex(self, *args, **kwargs):
        raise ConnectionError("Redis unavailable")

    async def get(self, *args, **kwargs):
        raise ConnectionError("Redis unavailable")

    def pipeline(self):
        raise ConnectionError("Redis unavailable")


@pytest.mark.asyncio
async def test_01_httponly_cookies_and_csrf_protection(async_client: AsyncClient) -> None:
    email = f"cookie-{uuid.uuid4().hex[:8]}@example.edu"
    reg = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword@123",
            "full_name": "Cookie Admin",
            "organisation_name": "Cookie Academy",
        },
    )
    assert reg.status_code == 201, reg.text

    # Verify HttpOnly cookies + CSRF cookie were issued
    set_cookie_headers = reg.headers.get_list("set-cookie")
    joined = "\n".join(set_cookie_headers).lower()
    assert "leadpilot_access_token=" in joined
    assert "leadpilot_refresh_token=" in joined
    assert "leadpilot_csrf_token=" in joined
    assert "httponly" in joined

    access_cookie = reg.cookies.get("leadpilot_access_token")
    csrf_cookie = reg.cookies.get("leadpilot_csrf_token")
    assert access_cookie and csrf_cookie

    # Use a fresh client with cookies only (no Authorization Bearer header)
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        cookies={
            "leadpilot_access_token": access_cookie,
            "leadpilot_csrf_token": csrf_cookie,
        },
    ) as cookie_client:
        # Safe GET works via HttpOnly cookie
        get_leads = await cookie_client.get("/api/v1/leads")
        assert get_leads.status_code == 200

        # Unsafe POST without X-CSRF-Token must be blocked (403)
        no_csrf = await cookie_client.post(
            "/api/v1/leads",
            json={"first_name": "CSRF", "phone": "9876543210"},
        )
        assert no_csrf.status_code == 403

        # Unsafe POST with mismatched X-CSRF-Token must be blocked (403)
        bad_csrf = await cookie_client.post(
            "/api/v1/leads",
            json={"first_name": "CSRF", "phone": "9876543210"},
            headers={"X-CSRF-Token": "wrong-csrf-token"},
        )
        assert bad_csrf.status_code == 403

        # Unsafe POST with matching X-CSRF-Token succeeds (201)
        ok_csrf = await cookie_client.post(
            "/api/v1/leads",
            json={"first_name": "CSRF", "phone": "9876543210"},
            headers={"X-CSRF-Token": csrf_cookie},
        )
        assert ok_csrf.status_code == 201


@pytest.mark.asyncio
async def test_02_refresh_rotation_and_logout_revocation(async_client: AsyncClient) -> None:
    reset_revoked_tokens()
    shared_redis = _SharedFakeRedis()
    set_revocation_redis_client(shared_redis)
    try:
        email = f"rotate-{uuid.uuid4().hex[:8]}@example.edu"
        reg = await async_client.post(
            "/api/v1/auth/register",
            json={
                "email": email,
                "password": "StrongPassword@123",
                "full_name": "Rotate User",
                "organisation_name": "Rotate Academy",
            },
        )
        assert reg.status_code == 201
        old_access = reg.json()["access_token"]
        old_refresh = reg.json()["refresh_token"]
        csrf_cookie = reg.cookies.get("leadpilot_csrf_token")
        assert csrf_cookie

        # Refresh via HttpOnly cookie + CSRF rotates token pair
        ref = await async_client.post(
            "/api/v1/auth/refresh",
            cookies={
                "leadpilot_refresh_token": old_refresh,
                "leadpilot_csrf_token": csrf_cookie,
            },
            headers={"X-CSRF-Token": csrf_cookie},
        )
        assert ref.status_code == 200, ref.text
        new_access = ref.json()["access_token"]
        new_refresh = ref.json()["refresh_token"]
        assert new_refresh != old_refresh

        # Replaying old refresh token must fail (401)
        replay = await async_client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": old_refresh},
        )
        assert replay.status_code == 401

        # Logout revokes current access token
        out = await async_client.post(
            "/api/v1/auth/logout",
            headers={"Authorization": f"Bearer {new_access}"},
        )
        assert out.status_code == 204

        # Revoked access token is rejected (401)
        me_after = await async_client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {new_access}"},
        )
        assert me_after.status_code == 401

        # Original pre-refresh access token still works unless logged out explicitly
        me_old = await async_client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {old_access}"},
        )
        assert me_old.status_code == 200
    finally:
        set_revocation_redis_client(None)
        reset_revoked_tokens()


@pytest.mark.asyncio
async def test_03_distributed_redis_rate_limiting_across_instances() -> None:
    reset_rate_limits()
    shared_redis = _SharedFakeRedis()
    set_rate_limit_redis_client(shared_redis)
    try:
        # Simulate two independent backend app instances sharing one Redis backend
        async with (
            AsyncClient(
                transport=ASGITransport(app=app, client=("203.0.113.50", 12345)),
                base_url="http://instance-a",
            ) as client_a,
            AsyncClient(
                transport=ASGITransport(app=app, client=("203.0.113.50", 12346)),
                base_url="http://instance-b",
            ) as client_b,
        ):
            for i in range(RATE_LIMIT_MAX):
                c = client_a if i % 2 == 0 else client_b
                resp = await c.post(
                    "/api/v1/auth/login",
                    json={"email": "nobody@example.edu", "password": "wrong-password"},
                )
                assert resp.status_code == 401, f"Attempt {i} got {resp.status_code}"

            # 11th request across either instance must return 429
            blocked = await client_b.post(
                "/api/v1/auth/login",
                json={"email": "nobody@example.edu", "password": "wrong-password"},
            )
            assert blocked.status_code == 429
    finally:
        set_rate_limit_redis_client(None)
        reset_rate_limits()


@pytest.mark.asyncio
async def test_04_rate_limiter_graceful_in_memory_fallback_when_redis_down() -> None:
    reset_rate_limits()
    set_rate_limit_redis_client(_FailingRedis())
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app, client=("203.0.113.99", 12345)),
            base_url="http://instance-fallback",
        ) as client:
            for i in range(RATE_LIMIT_MAX):
                resp = await client.post(
                    "/api/v1/auth/login",
                    json={"email": "nobody@example.edu", "password": "wrong-password"},
                )
                assert resp.status_code == 401

            blocked = await client.post(
                "/api/v1/auth/login",
                json={"email": "nobody@example.edu", "password": "wrong-password"},
            )
            assert blocked.status_code == 429
    finally:
        set_rate_limit_redis_client(None)
        reset_rate_limits()
