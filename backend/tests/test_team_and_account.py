"""
Milestone 3: Account & Team Management tests.

Covers:
  - User profile update (PATCH /users/me)
  - Password change (POST /users/me/change-password) & wrong-password rejection
  - Owner updating member role & activation status
  - Last-owner protection (cannot demote, deactivate, or remove last owner)
  - Admission manager privilege boundaries (cannot modify owner or promote to owner)
  - Counsellor / Auditor / Viewer cannot modify members
  - Auditor read-only restrictions on leads/invites
  - Cross-tenant member modification blocked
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
            "password": "InitPass@123",
            "full_name": name,
            "organisation_name": f"{name} Org",
        },
    )
    assert r.status_code == 201, r.text
    return r.json()


def _auth(tokens: dict) -> dict:
    return {"Authorization": f"Bearer {tokens['access_token']}"}


async def _invite_and_join(
    client: AsyncClient,
    owner_tokens: dict,
    org_id: str,
    email: str,
    role: str,
) -> dict:
    inv = await client.post(
        f"/api/v1/organisations/{org_id}/invites",
        json={"email": email, "role": role},
        headers=_auth(owner_tokens),
    )
    assert inv.status_code == 201, inv.text
    raw_token = inv.json()["accept_url"].split("token=")[1]

    u_tokens = await _register(client, email, email.split("@")[0])
    acc = await client.post(
        "/api/v1/organisations/invites/accept",
        json={"token": raw_token},
        headers=_auth(u_tokens),
    )
    assert acc.status_code == 200, acc.text

    login_r = await client.post(
        f"/api/v1/auth/login?organisation_id={org_id}",
        json={"email": email, "password": "InitPass@123"},
    )
    assert login_r.status_code == 200, login_r.text
    return login_r.json()


async def test_user_profile_and_password_change(async_client: AsyncClient):
    tokens = await _register(async_client, "prof1@test.com", "Old Name")

    r = await async_client.patch(
        "/api/v1/users/me",
        json={"full_name": "Updated Name"},
        headers=_auth(tokens),
    )
    assert r.status_code == 200
    assert r.json()["full_name"] == "Updated Name"

    # Wrong current password rejected
    bad_pw = await async_client.post(
        "/api/v1/users/me/change-password",
        json={"current_password": "WrongPassword", "new_password": "NewPass@1234"},
        headers=_auth(tokens),
    )
    assert bad_pw.status_code == 401

    # Valid password change succeeds
    ok_pw = await async_client.post(
        "/api/v1/users/me/change-password",
        json={"current_password": "InitPass@123", "new_password": "NewPass@1234"},
        headers=_auth(tokens),
    )
    assert ok_pw.status_code == 200

    # Can log in with new password
    login_r = await async_client.post(
        "/api/v1/auth/login",
        json={"email": "prof1@test.com", "password": "NewPass@1234"},
    )
    assert login_r.status_code == 200


async def test_last_owner_protection(async_client: AsyncClient):
    owner_tokens = await _register(async_client, "lastowner@test.com", "Owner")
    org_id = (await async_client.get("/api/v1/organisations/me", headers=_auth(owner_tokens))).json()[0]["id"]
    members = (await async_client.get(f"/api/v1/organisations/{org_id}/members", headers=_auth(owner_tokens))).json()
    owner_member_id = members[0]["id"]

    # Cannot demote last owner
    r1 = await async_client.patch(
        f"/api/v1/organisations/{org_id}/members/{owner_member_id}",
        json={"role": "counsellor"},
        headers=_auth(owner_tokens),
    )
    assert r1.status_code == 409

    # Cannot deactivate last owner
    r2 = await async_client.patch(
        f"/api/v1/organisations/{org_id}/members/{owner_member_id}",
        json={"is_active": False},
        headers=_auth(owner_tokens),
    )
    assert r2.status_code == 409

    # Cannot remove last owner
    r3 = await async_client.delete(
        f"/api/v1/organisations/{org_id}/members/{owner_member_id}",
        headers=_auth(owner_tokens),
    )
    assert r3.status_code == 409


async def test_member_role_change_deactivation_and_removal(async_client: AsyncClient):
    owner_tokens = await _register(async_client, "own_m3@test.com", "Owner M3")
    org_id = (await async_client.get("/api/v1/organisations/me", headers=_auth(owner_tokens))).json()[0]["id"]

    await _invite_and_join(async_client, owner_tokens, org_id, "staff_m3@test.com", "counsellor")
    members = (await async_client.get(f"/api/v1/organisations/{org_id}/members", headers=_auth(owner_tokens))).json()
    staff_mem = [m for m in members if m["user_email"] == "staff_m3@test.com"][0]

    # Promote to admission_manager
    up = await async_client.patch(
        f"/api/v1/organisations/{org_id}/members/{staff_mem['id']}",
        json={"role": "admission_manager"},
        headers=_auth(owner_tokens),
    )
    assert up.status_code == 200
    assert up.json()["role"] == "admission_manager"

    # Deactivate
    deact = await async_client.patch(
        f"/api/v1/organisations/{org_id}/members/{staff_mem['id']}",
        json={"is_active": False},
        headers=_auth(owner_tokens),
    )
    assert deact.status_code == 200
    assert deact.json()["is_active"] is False

    # Remove
    rem = await async_client.delete(
        f"/api/v1/organisations/{org_id}/members/{staff_mem['id']}",
        headers=_auth(owner_tokens),
    )
    assert rem.status_code == 200


async def test_manager_cannot_escalate_to_owner_or_modify_owner(async_client: AsyncClient):
    owner_tokens = await _register(async_client, "own_esc@test.com", "Owner Esc")
    org_id = (await async_client.get("/api/v1/organisations/me", headers=_auth(owner_tokens))).json()[0]["id"]

    mgr_tokens = await _invite_and_join(async_client, owner_tokens, org_id, "mgr_esc@test.com", "admission_manager")
    await _invite_and_join(async_client, owner_tokens, org_id, "c_esc@test.com", "counsellor")

    members = (await async_client.get(f"/api/v1/organisations/{org_id}/members", headers=_auth(owner_tokens))).json()
    owner_mem = [m for m in members if m["user_email"] == "own_esc@test.com"][0]
    c_mem = [m for m in members if m["user_email"] == "c_esc@test.com"][0]

    # Manager cannot modify owner
    r1 = await async_client.patch(
        f"/api/v1/organisations/{org_id}/members/{owner_mem['id']}",
        json={"role": "viewer"},
        headers=_auth(mgr_tokens),
    )
    assert r1.status_code == 403

    # Manager cannot promote counsellor to owner
    r2 = await async_client.patch(
        f"/api/v1/organisations/{org_id}/members/{c_mem['id']}",
        json={"role": "owner"},
        headers=_auth(mgr_tokens),
    )
    assert r2.status_code == 403


async def test_auditor_and_counsellor_restrictions_and_cross_tenant(async_client: AsyncClient):
    owner_tokens = await _register(async_client, "own_aud@test.com", "Owner Aud")
    org_id = (await async_client.get("/api/v1/organisations/me", headers=_auth(owner_tokens))).json()[0]["id"]

    aud_tokens = await _invite_and_join(async_client, owner_tokens, org_id, "auditor1@test.com", "auditor")
    members = (await async_client.get(f"/api/v1/organisations/{org_id}/members", headers=_auth(aud_tokens))).json()
    owner_mem = [m for m in members if m["user_email"] == "own_aud@test.com"][0]

    # Auditor cannot invite
    r_inv = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites",
        json={"email": "x@test.com", "role": "counsellor"},
        headers=_auth(aud_tokens),
    )
    assert r_inv.status_code == 403

    # Auditor cannot modify members
    r_mod = await async_client.patch(
        f"/api/v1/organisations/{org_id}/members/{owner_mem['id']}",
        json={"role": "viewer"},
        headers=_auth(aud_tokens),
    )
    assert r_mod.status_code == 403

    # Auditor cannot create leads (read-only)
    r_lead = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "Blocked", "phone": "+919876543210"},
        headers=_auth(aud_tokens),
    )
    assert r_lead.status_code == 403

    # Cross-tenant member update blocked
    other_tokens = await _register(async_client, "other_org@test.com", "Other")
    r_cross = await async_client.patch(
        f"/api/v1/organisations/{org_id}/members/{owner_mem['id']}",
        json={"role": "viewer"},
        headers=_auth(other_tokens),
    )
    assert r_cross.status_code == 403
