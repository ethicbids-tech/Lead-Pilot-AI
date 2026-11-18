from __future__ import annotations

import pytest
import pytest_asyncio
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_success(async_client: AsyncClient, test_user_data: dict):
    resp = await async_client.post("/api/v1/auth/register", json=test_user_data)
    assert resp.status_code == 201
    data = resp.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == test_user_data["email"]


@pytest.mark.asyncio
async def test_register_duplicate_email(async_client: AsyncClient, test_user_data: dict):
    # First registration
    await async_client.post("/api/v1/auth/register", json=test_user_data)
    # Second with same email
    resp = await async_client.post("/api/v1/auth/register", json=test_user_data)
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_login_success(async_client: AsyncClient, test_user_data: dict):
    await async_client.post("/api/v1/auth/register", json=test_user_data)
    resp = await async_client.post(
        "/api/v1/auth/login",
        json={"email": test_user_data["email"], "password": test_user_data["password"]},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["user"]["email"] == test_user_data["email"]


@pytest.mark.asyncio
async def test_login_wrong_password(async_client: AsyncClient, test_user_data: dict):
    await async_client.post("/api/v1/auth/register", json=test_user_data)
    resp = await async_client.post(
        "/api/v1/auth/login",
        json={"email": test_user_data["email"], "password": "wrongpassword"},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_refresh_token(async_client: AsyncClient, test_user_data: dict):
    reg = await async_client.post("/api/v1/auth/register", json=test_user_data)
    refresh_token = reg.json()["refresh_token"]

    resp = await async_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data


@pytest.mark.asyncio
async def test_get_me_authenticated(async_client: AsyncClient, test_user_data: dict):
    reg = await async_client.post("/api/v1/auth/register", json=test_user_data)
    access_token = reg.json()["access_token"]

    resp = await async_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["email"] == test_user_data["email"]


@pytest.mark.asyncio
async def test_get_me_unauthenticated(async_client: AsyncClient):
    resp = await async_client.get("/api/v1/auth/me")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_logout(async_client: AsyncClient, test_user_data: dict):
    reg = await async_client.post("/api/v1/auth/register", json=test_user_data)
    access_token = reg.json()["access_token"]

    resp = await async_client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_register_short_password(async_client: AsyncClient):
    resp = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "user@example.com",
            "password": "short",
            "full_name": "User",
            "organisation_name": "Org",
        },
    )
    assert resp.status_code == 422
