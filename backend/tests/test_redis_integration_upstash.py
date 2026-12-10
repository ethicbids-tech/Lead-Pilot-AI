from __future__ import annotations

import uuid
from unittest.mock import AsyncMock

import httpx
import pytest

from app.core import rate_limit, token_store
from app.core.config import settings
from app.core.redis_client import create_async_redis_client
from app.main import app


def test_create_async_redis_client_enforces_tls_for_rediss(monkeypatch):
    captured: dict = {}

    def fake_from_url(url: str, **kwargs):
        captured["url"] = url
        captured["kwargs"] = kwargs
        return AsyncMock()

    monkeypatch.setattr("app.core.redis_client.aioredis.from_url", fake_from_url)
    create_async_redis_client("rediss://default:secret@example.upstash.io:6379")
    assert captured["kwargs"]["ssl_cert_reqs"] == "required"
    assert captured["kwargs"]["socket_connect_timeout"] == settings.REDIS_CONNECT_TIMEOUT
    assert captured["kwargs"]["socket_timeout"] == settings.REDIS_SOCKET_TIMEOUT
    assert captured["kwargs"]["decode_responses"] is True


@pytest.mark.asyncio
async def test_ready_endpoint_checks_redis_and_fails_closed_without_leaking_url(monkeypatch):
    fake_client = AsyncMock()
    fake_client.ping = AsyncMock(return_value=True)
    token_store.set_revocation_redis_client(fake_client)
    monkeypatch.setattr(settings, "REDIS_URL", "rediss://default:super-secret-pw@allowed-jaguar-214059.upstash.io:6379")

    try:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://testserver",
        ) as client:
            ok = await client.get("/ready")
            assert ok.status_code == 200
            assert ok.json()["redis"] == "connected"
            assert "super-secret-pw" not in ok.text

            fake_client.ping = AsyncMock(side_effect=ConnectionError("redis down"))
            monkeypatch.setattr(settings, "ENVIRONMENT", "production")
            monkeypatch.setattr(settings, "REDIS_FAIL_CLOSED_IN_PRODUCTION", True)
            fail = await client.get("/ready")
            assert fail.status_code == 503
            assert fail.json()["redis"] == "disconnected"
            assert "super-secret-pw" not in fail.text
            assert "upstash.io" not in fail.text
    finally:
        await token_store.close_revocation_redis_client()


@pytest.mark.asyncio
async def test_close_redis_clients_cleanly():
    fake_rev = AsyncMock()
    fake_rl = AsyncMock()
    token_store.set_revocation_redis_client(fake_rev)
    rate_limit.set_rate_limit_redis_client(fake_rl)

    await token_store.close_revocation_redis_client()
    await rate_limit.close_rate_limit_redis_client()

    fake_rev.aclose.assert_awaited_once()
    fake_rl.aclose.assert_awaited_once()
    assert token_store._redis_client is None
    assert rate_limit._redis_client is None
