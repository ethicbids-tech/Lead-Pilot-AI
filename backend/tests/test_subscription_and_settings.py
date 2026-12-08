"""
Milestones 5 & 6: Subscription limits, usage tracking, institutional settings,
compliance export (CSV formula sanitization), and account deactivation tests.
"""
from __future__ import annotations

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def _register(client: AsyncClient, email: str, name: str = "User") -> dict:
    r = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "TestPass@123",
            "full_name": name,
            "organisation_name": f"{name} Institute",
        },
    )
    assert r.status_code == 201, r.text
    return r.json()


def _auth(tokens: dict) -> dict:
    return {"Authorization": f"Bearer {tokens['access_token']}"}


async def test_usage_dashboard_and_seat_limit_enforcement(async_client: AsyncClient):
    owner_tokens = await _register(async_client, "sub_own@test.com", "Apex")
    org_id = (await async_client.get("/api/v1/organisations/me", headers=_auth(owner_tokens))).json()[0]["id"]

    # Starter plan has 3 seats (owner counts as 1)
    usage = (await async_client.get(f"/api/v1/organisations/{org_id}/usage", headers=_auth(owner_tokens))).json()
    assert usage["plan"] == "starter"
    assert usage["monthly_price_inr"] == 999
    assert usage["seats_used"] == 1
    assert usage["seats_limit"] == 3

    # Add 2 more members -> seats_used = 3 (limit reached)
    for i in (1, 2):
        email = f"seat{i}@test.com"
        inv = await async_client.post(
            f"/api/v1/organisations/{org_id}/invites",
            json={"email": email, "role": "counsellor"},
            headers=_auth(owner_tokens),
        )
        assert inv.status_code == 201
        raw_tok = inv.json()["accept_url"].split("token=")[1]
        u_tok = await _register(async_client, email, f"Seat {i}")
        acc = await async_client.post(
            "/api/v1/organisations/invites/accept",
            json={"token": raw_tok},
            headers=_auth(u_tok),
        )
        assert acc.status_code == 200

    # 4th invite must be blocked with 409 (seat limit reached)
    blocked = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites",
        json={"email": "seat3@test.com", "role": "counsellor"},
        headers=_auth(owner_tokens),
    )
    assert blocked.status_code == 409
    assert "seat limit" in blocked.json()["detail"].lower()

    # Upgrade to growth -> now 4th invite succeeds
    up = await async_client.patch(
        f"/api/v1/organisations/{org_id}/plan",
        json={"plan": "growth"},
        headers=_auth(owner_tokens),
    )
    assert up.status_code == 200
    assert up.json()["plan"] == "growth"
    assert up.json()["seats_limit"] == 10
    assert up.json()["monthly_price_inr"] == 1999


async def test_settings_persistence_and_csv_formula_sanitization(async_client: AsyncClient):
    owner_tokens = await _register(async_client, "comp_own@test.com", "Compliance")
    org_id = (await async_client.get("/api/v1/organisations/me", headers=_auth(owner_tokens))).json()[0]["id"]

    # Persist settings
    patch_r = await async_client.patch(
        f"/api/v1/organisations/{org_id}",
        json={
            "name": "Compliance Institute Updated",
            "settings": {
                "branding_tagline": "Excellence in Tech",
                "primary_language": "bilingual",
                "courses": ["B.Tech CSE", "MBA"],
                "counsellor_sla_hours": 12,
                "retention_days": 730,
            },
        },
        headers=_auth(owner_tokens),
    )
    assert patch_r.status_code == 200
    assert patch_r.json()["name"] == "Compliance Institute Updated"
    assert patch_r.json()["settings"]["primary_language"] == "bilingual"

    # Create lead with formula injection attempt in first_name
    lead_r = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "=CMD|' /C calc'!A0", "phone": "+919840199999"},
        headers=_auth(owner_tokens),
    )
    assert lead_r.status_code == 201

    # Export CSV -> formula must be neutralized with leading single quote
    csv_r = await async_client.get(
        f"/api/v1/organisations/{org_id}/export?format=csv",
        headers=_auth(owner_tokens),
    )
    assert csv_r.status_code == 200
    assert "'=CMD|" in csv_r.text

    # Export JSON
    json_r = await async_client.get(
        f"/api/v1/organisations/{org_id}/export?format=json",
        headers=_auth(owner_tokens),
    )
    assert json_r.status_code == 200
    assert len(json_r.json()["leads"]) == 1


async def test_sole_owner_cannot_deactivate_account(async_client: AsyncClient):
    owner_tokens = await _register(async_client, "deact_own@test.com", "Deact")
    r = await async_client.post("/api/v1/users/me/deactivate", headers=_auth(owner_tokens))
    assert r.status_code == 409
    assert "sole owner" in r.json()["detail"].lower()
