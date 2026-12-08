from __future__ import annotations

import pytest
from httpx import AsyncClient


async def register_user(client: AsyncClient, email: str, org_name: str) -> dict:
    """Helper: register a user and return the token response."""
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "securepass123",
            "full_name": "Test User",
            "organisation_name": org_name,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


@pytest.mark.asyncio
async def test_create_organisation(async_client: AsyncClient, create_user_and_org):
    tokens, _ = create_user_and_org
    access_token = tokens["access_token"]

    resp = await async_client.post(
        "/api/v1/organisations",
        json={"name": "New Org"},
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "New Org"
    assert "slug" in data


@pytest.mark.asyncio
async def test_get_organisation_as_member(async_client: AsyncClient, create_user_and_org):
    tokens, _ = create_user_and_org
    access_token = tokens["access_token"]
    # The org was created during registration
    org_id = tokens["access_token"]  # We need to get the org_id from the token

    # List orgs to get the id
    resp = await async_client.get(
        "/api/v1/organisations",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert resp.status_code == 200
    orgs = resp.json()
    assert len(orgs) >= 1
    org_id = orgs[0]["id"]

    resp = await async_client.get(
        f"/api/v1/organisations/{org_id}",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["id"] == org_id


@pytest.mark.asyncio
async def test_get_organisation_as_non_member(async_client: AsyncClient, create_user_and_org):
    tokens_a, _ = create_user_and_org

    # Register a second user/org
    tokens_b = await register_user(async_client, "user_b@example.com", "Org B")

    # Get org B's id
    resp = await async_client.get(
        "/api/v1/organisations",
        headers={"Authorization": f"Bearer {tokens_b['access_token']}"},
    )
    org_b_id = resp.json()[0]["id"]

    # User A tries to access Org B
    resp = await async_client.get(
        f"/api/v1/organisations/{org_b_id}",
        headers={"Authorization": f"Bearer {tokens_a['access_token']}"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_invite_member(async_client: AsyncClient, create_user_and_org):
    tokens, _ = create_user_and_org
    access_token = tokens["access_token"]

    # Get org id
    resp = await async_client.get(
        "/api/v1/organisations",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    org_id = resp.json()[0]["id"]

    # Invite new user
    resp = await async_client.post(
        f"/api/v1/organisations/{org_id}/invite",
        json={"email": "invitee@example.com", "role": "counsellor"},
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert "token" in data
    assert data["email"] == "invitee@example.com"


@pytest.mark.asyncio
async def test_accept_invite(async_client: AsyncClient, create_user_and_org):
    tokens, _ = create_user_and_org
    access_token = tokens["access_token"]

    # Get org id
    resp = await async_client.get(
        "/api/v1/organisations",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    org_id = resp.json()[0]["id"]

    # Invite
    resp = await async_client.post(
        f"/api/v1/organisations/{org_id}/invite",
        json={"email": "invitee2@example.com", "role": "viewer"},
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert resp.status_code == 201
    invite_token = resp.json()["token"]

    # Register invitee
    tokens_invitee = await register_user(async_client, "invitee2@example.com", "Invitee Org")

    # Accept invite
    resp = await async_client.post(
        "/api/v1/organisations/invites/accept",
        json={"token": invite_token},
        headers={"Authorization": f"Bearer {tokens_invitee['access_token']}"},
    )
    assert resp.status_code == 200
    assert resp.json()["role"] == "viewer"


@pytest.mark.asyncio
async def test_tenant_isolation(async_client: AsyncClient):
    """User from org A cannot access org B's data."""
    tokens_a = await register_user(async_client, "usera@example.com", "Org A")
    tokens_b = await register_user(async_client, "userb@example.com", "Org B")

    # Get org B id
    resp = await async_client.get(
        "/api/v1/organisations",
        headers={"Authorization": f"Bearer {tokens_b['access_token']}"},
    )
    org_b_id = resp.json()[0]["id"]

    # User A tries to access Org B
    resp = await async_client.get(
        f"/api/v1/organisations/{org_b_id}",
        headers={"Authorization": f"Bearer {tokens_a['access_token']}"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_list_organisations(async_client: AsyncClient, create_user_and_org):
    tokens, _ = create_user_and_org
    access_token = tokens["access_token"]

    resp = await async_client.get(
        "/api/v1/organisations",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


@pytest.mark.asyncio
async def test_get_my_organisations_alias(async_client: AsyncClient, create_user_and_org):
    tokens, _ = create_user_and_org
    access_token = tokens["access_token"]

    resp = await async_client.get(
        "/api/v1/organisations/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


@pytest.mark.asyncio
async def test_get_organisation_members(async_client: AsyncClient, create_user_and_org):
    tokens, _ = create_user_and_org
    access_token = tokens["access_token"]

    # Get org id
    resp = await async_client.get(
        "/api/v1/organisations/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    org_id = resp.json()[0]["id"]

    # Get members
    resp = await async_client.get(
        f"/api/v1/organisations/{org_id}/members",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert resp.status_code == 200
    members = resp.json()
    assert len(members) >= 1
    assert "user_email" in members[0]
    assert "user_name" in members[0]
    assert "role" in members[0]
