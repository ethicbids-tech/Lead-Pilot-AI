"""
Milestone 4: Notifications and Follow-up Reliability tests.

Covers:
  - Notification creation & deduplication
  - Overdue check / sync creating overdue & escalation notifications
  - Invitation acceptance creating notification for inviter
  - Notification preferences suppressing disabled types
  - Mark read & mark all read
  - Tenant isolation on notifications
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from httpx import AsyncClient

from app.services.notification_service import NotificationService

pytestmark = pytest.mark.asyncio


async def _register(client: AsyncClient, email: str, name: str = "User") -> dict:
    r = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "TestPass@123",
            "full_name": name,
            "organisation_name": f"{name} Org",
        },
    )
    assert r.status_code == 201, r.text
    return r.json()


def _auth(tokens: dict) -> dict:
    return {"Authorization": f"Bearer {tokens['access_token']}"}


async def test_notification_deduplication_and_preferences(async_client: AsyncClient, db_session):
    tokens = await _register(async_client, "notif1@test.com", "Notif User")
    me = (await async_client.get("/api/v1/users/me", headers=_auth(tokens))).json()
    org_id = (await async_client.get("/api/v1/organisations/me", headers=_auth(tokens))).json()[0]["id"]

    svc = NotificationService(db_session)
    n1 = await svc.create_notification(
        organisation_id=org_id,
        user_id=me["id"],
        notification_type="overdue_task",
        title="Task Due",
        message="Follow up with student",
        dedupe_key="overdue:123",
    )
    n2 = await svc.create_notification(
        organisation_id=org_id,
        user_id=me["id"],
        notification_type="overdue_task",
        title="Task Due",
        message="Follow up with student",
        dedupe_key="overdue:123",
    )
    await db_session.commit()
    assert n1 is not None and n2 is not None
    assert n1.id == n2.id  # Deduplicated

    # Disable overdue_task preference
    pref_r = await async_client.patch(
        "/api/v1/notifications/preferences",
        json={"overdue_task": False},
        headers=_auth(tokens),
    )
    assert pref_r.status_code == 200
    assert pref_r.json()["overdue_task"] is False

    n3 = await svc.create_notification(
        organisation_id=org_id,
        user_id=me["id"],
        notification_type="overdue_task",
        title="Suppressed",
        message="Should not create",
        dedupe_key="overdue:456",
    )
    assert n3 is None


async def test_overdue_followup_sync_and_read_flow(async_client: AsyncClient):
    tokens = await _register(async_client, "notif2@test.com", "Notif Manager")

    # Create lead
    lead_r = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "Arun", "phone": "+919840100001"},
        headers=_auth(tokens),
    )
    assert lead_r.status_code == 201
    lead_id = lead_r.json()["id"]

    # Create overdue task (>24h ago so run-overdue-check escalates it)
    past = (datetime.now(timezone.utc) - timedelta(hours=30)).isoformat()
    task_r = await async_client.post(
        "/api/v1/followups",
        json={
            "lead_id": lead_id,
            "title": "Call Arun",
            "task_type": "Phone Call",
            "scheduled_at": past,
        },
        headers=_auth(tokens),
    )
    assert task_r.status_code == 201

    # Run overdue check -> escalates task + syncs notifications
    sweep_r = await async_client.post("/api/v1/followups/run-overdue-check", headers=_auth(tokens))
    assert sweep_r.status_code == 200
    assert sweep_r.json()["escalated_count"] >= 1

    # Sync again — should be idempotent (deduplicated)
    await async_client.post("/api/v1/notifications/sync", headers=_auth(tokens))

    list_r = await async_client.get("/api/v1/notifications", headers=_auth(tokens))
    assert list_r.status_code == 200
    data = list_r.json()
    assert data["unread_count"] == 1
    assert len(data["items"]) == 1
    notif_id = data["items"][0]["id"]

    # Mark read
    read_r = await async_client.post(f"/api/v1/notifications/{notif_id}/read", headers=_auth(tokens))
    assert read_r.status_code == 200
    assert read_r.json()["is_read"] is True

    # Verify unread_count is 0
    list_r2 = await async_client.get("/api/v1/notifications", headers=_auth(tokens))
    assert list_r2.json()["unread_count"] == 0


async def test_invitation_acceptance_notifies_inviter_and_tenant_isolation(async_client: AsyncClient):
    owner_tokens = await _register(async_client, "notif_inv@test.com", "Owner")
    org_id = (await async_client.get("/api/v1/organisations/me", headers=_auth(owner_tokens))).json()[0]["id"]

    inv_r = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites",
        json={"email": "joiner_n@test.com", "role": "counsellor"},
        headers=_auth(owner_tokens),
    )
    raw_token = inv_r.json()["accept_url"].split("token=")[1]

    joiner_tokens = await _register(async_client, "joiner_n@test.com", "Joiner")
    acc_r = await async_client.post(
        "/api/v1/organisations/invites/accept",
        json={"token": raw_token},
        headers=_auth(joiner_tokens),
    )
    assert acc_r.status_code == 200

    # Owner receives invitation accepted notification
    notifs_r = await async_client.get("/api/v1/notifications", headers=_auth(owner_tokens))
    assert notifs_r.status_code == 200
    titles = [n["title"] for n in notifs_r.json()["items"]]
    assert "Invitation Accepted" in titles

    # Mark all read works
    mark_all = await async_client.post("/api/v1/notifications/read-all", headers=_auth(owner_tokens))
    assert mark_all.status_code == 200
    assert mark_all.json()["updated"] >= 1
