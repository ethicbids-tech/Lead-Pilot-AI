"""
Invitation system tests.

Tests:
 1. Authorised invitation creation (owner)
 2. Authorised invitation creation (admission_manager)
 3. Unauthorised invitation creation (counsellor cannot invite)
 4. Unauthorised invitation creation (unauthenticated)
 5. Cross-tenant invitation attempt
 6. Invalid role in invite request
 7. Invite acceptance — valid token
 8. Invite acceptance — invalid token
 9. Invite acceptance — expired token
10. Invite acceptance — reused token (single-use enforcement)
11. Invite acceptance — revoked token
12. Invitation revocation
13. Resend invite (token rotation — old token invalidated)
14. List pending invites
15. Role assigned correctly on acceptance
16. Audit logs recorded for create, accept, revoke, resend
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog
from app.models.organisation_invite import OrganisationInvite


pytestmark = pytest.mark.asyncio


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _create_user_and_login(
    async_client: AsyncClient, email: str, name: str = "Test User"
) -> dict[str, Any]:
    reg = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "TestPass@123",
            "full_name": name,
            "organisation_name": f"{name}'s Org",
        },
    )
    assert reg.status_code == 201, reg.text
    return reg.json()


def _auth(tokens: dict[str, Any]) -> dict[str, str]:
    return {"Authorization": f"Bearer {tokens['access_token']}"}


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_01_owner_can_invite(async_client: AsyncClient, db_session: AsyncSession) -> None:
    """Owner can create an invitation for a counsellor and raw token is not stored in DB."""
    tokens = await _create_user_and_login(async_client, "owner_inv1@test.com", "Owner Inv1")
    orgs_r = await async_client.get("/api/v1/organisations/me", headers=_auth(tokens))
    org_id = orgs_r.json()[0]["id"]

    r = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites",
        json={"email": "invitee1@test.com", "role": "counsellor"},
        headers=_auth(tokens),
    )
    assert r.status_code == 201, r.text
    data = r.json()
    assert data["email"] == "invitee1@test.com"
    assert data["role"] == "counsellor"
    assert data["email_sent"] is True
    assert "accept_url" in data
    assert "token=" in data["accept_url"]
    assert "token" not in data

    # Verify DB stores only the SHA-256 hash, not raw token
    raw_token = data["accept_url"].split("token=")[1]
    expected_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    res = await db_session.execute(
        select(OrganisationInvite).where(OrganisationInvite.email == "invitee1@test.com")
    )
    inv = res.scalar_one()
    assert inv.token == expected_hash
    assert inv.token != raw_token


@pytest.mark.asyncio
async def test_02_admission_manager_can_invite(async_client: AsyncClient) -> None:
    """admission_manager role can send invitations."""
    owner_tokens = await _create_user_and_login(async_client, "owner_inv2@test.com", "Owner Inv2")
    orgs_r = await async_client.get("/api/v1/organisations/me", headers=_auth(owner_tokens))
    org_id = orgs_r.json()[0]["id"]

    mgr_tokens = await _create_user_and_login(async_client, "mgr_inv2@test.com", "Manager Inv2")

    inv_r = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites",
        json={"email": "mgr_inv2@test.com", "role": "admission_manager"},
        headers=_auth(owner_tokens),
    )
    assert inv_r.status_code == 201
    raw_token = inv_r.json()["accept_url"].split("token=")[1]

    accept_r = await async_client.post(
        "/api/v1/organisations/invites/accept",
        json={"token": raw_token},
        headers=_auth(mgr_tokens),
    )
    assert accept_r.status_code == 200

    # Log in as manager scoped to this org so JWT org/role claims match
    mgr_org_tokens = (
        await async_client.post(
            f"/api/v1/auth/login?organisation_id={org_id}",
            json={"email": "mgr_inv2@test.com", "password": "TestPass@123"},
        )
    ).json()

    r = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites",
        json={"email": "new_counsellor@test.com", "role": "counsellor"},
        headers=_auth(mgr_org_tokens),
    )
    assert r.status_code == 201, r.text


@pytest.mark.asyncio
async def test_03_counsellor_cannot_invite(async_client: AsyncClient) -> None:
    """Counsellors do not have permission to send invitations."""
    owner_tokens = await _create_user_and_login(async_client, "owner_inv3@test.com", "Owner Inv3")
    orgs_r = await async_client.get("/api/v1/organisations/me", headers=_auth(owner_tokens))
    org_id = orgs_r.json()[0]["id"]

    c_tokens = await _create_user_and_login(async_client, "counsel_inv3@test.com", "Counsel Inv3")
    inv_r = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites",
        json={"email": "counsel_inv3@test.com", "role": "counsellor"},
        headers=_auth(owner_tokens),
    )
    raw_token = inv_r.json()["accept_url"].split("token=")[1]
    await async_client.post(
        "/api/v1/organisations/invites/accept",
        json={"token": raw_token},
        headers=_auth(c_tokens),
    )

    r = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites",
        json={"email": "another@test.com", "role": "counsellor"},
        headers=_auth(c_tokens),
    )
    assert r.status_code == 403, r.text


@pytest.mark.asyncio
async def test_04_unauthenticated_cannot_invite(async_client: AsyncClient) -> None:
    """Unauthenticated requests are rejected."""
    r = await async_client.post(
        "/api/v1/organisations/00000000-0000-0000-0000-000000000001/invites",
        json={"email": "x@x.com", "role": "counsellor"},
    )
    assert r.status_code == 401, r.text


@pytest.mark.asyncio
async def test_05_cross_tenant_invite_blocked(async_client: AsyncClient) -> None:
    """A user cannot invite to an organisation they don't belong to."""
    tokens_a = await _create_user_and_login(async_client, "org_a_inv5@test.com", "Org A")
    tokens_b = await _create_user_and_login(async_client, "org_b_inv5@test.com", "Org B")

    orgs_a = await async_client.get("/api/v1/organisations/me", headers=_auth(tokens_a))
    org_a_id = orgs_a.json()[0]["id"]

    r = await async_client.post(
        f"/api/v1/organisations/{org_a_id}/invites",
        json={"email": "victim@test.com", "role": "counsellor"},
        headers=_auth(tokens_b),
    )
    assert r.status_code == 403, r.text


@pytest.mark.asyncio
async def test_06_invalid_role_rejected(async_client: AsyncClient) -> None:
    """Invitations with invalid roles are rejected with HTTP 422."""
    tokens = await _create_user_and_login(async_client, "owner_inv6@test.com", "Owner Inv6")
    orgs_r = await async_client.get("/api/v1/organisations/me", headers=_auth(tokens))
    org_id = orgs_r.json()[0]["id"]

    r = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites",
        json={"email": "x@test.com", "role": "super_admin"},
        headers=_auth(tokens),
    )
    assert r.status_code == 422, r.text


@pytest.mark.asyncio
async def test_07_valid_token_acceptance(async_client: AsyncClient) -> None:
    """A valid raw token can be previewed and used to accept an invitation."""
    owner_tokens = await _create_user_and_login(async_client, "owner_inv7@test.com", "Owner Inv7")
    orgs_r = await async_client.get("/api/v1/organisations/me", headers=_auth(owner_tokens))
    org_id = orgs_r.json()[0]["id"]

    inv_r = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites",
        json={"email": "new7@test.com", "role": "auditor"},
        headers=_auth(owner_tokens),
    )
    assert inv_r.status_code == 201
    raw_token = inv_r.json()["accept_url"].split("token=")[1]

    # Preview endpoint works without auth
    prev_r = await async_client.get(f"/api/v1/organisations/invites/preview?token={raw_token}")
    assert prev_r.status_code == 200
    assert prev_r.json()["role"] == "auditor"
    assert prev_r.json()["email"] == "new7@test.com"

    new_tokens = await _create_user_and_login(async_client, "new7@test.com", "New7")
    accept_r = await async_client.post(
        "/api/v1/organisations/invites/accept",
        json={"token": raw_token},
        headers=_auth(new_tokens),
    )
    assert accept_r.status_code == 200, accept_r.text
    assert accept_r.json()["role"] == "auditor"


@pytest.mark.asyncio
async def test_08_invalid_token_rejected(async_client: AsyncClient) -> None:
    """A bogus token returns 404."""
    tokens = await _create_user_and_login(async_client, "user_inv8@test.com", "User Inv8")
    r = await async_client.post(
        "/api/v1/organisations/invites/accept",
        json={"token": "completely-invalid-token-xyz"},
        headers=_auth(tokens),
    )
    assert r.status_code == 404, r.text


@pytest.mark.asyncio
async def test_09_expired_token_rejected(async_client: AsyncClient, db_session: AsyncSession) -> None:
    """An expired invitation token returns 409."""
    owner_tokens = await _create_user_and_login(async_client, "owner_inv9@test.com", "Owner Inv9")
    orgs_r = await async_client.get("/api/v1/organisations/me", headers=_auth(owner_tokens))
    org_id = orgs_r.json()[0]["id"]

    inv_r = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites",
        json={"email": "expired9@test.com", "role": "counsellor"},
        headers=_auth(owner_tokens),
    )
    assert inv_r.status_code == 201
    raw_token = inv_r.json()["accept_url"].split("token=")[1]

    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    result = await db_session.execute(
        select(OrganisationInvite).where(OrganisationInvite.token == token_hash)
    )
    invite = result.scalar_one_or_none()
    assert invite is not None
    invite.expires_at = datetime.now(timezone.utc) - timedelta(days=1)
    await db_session.commit()

    new_tokens = await _create_user_and_login(async_client, "expired9@test.com", "Exp9")
    accept_r = await async_client.post(
        "/api/v1/organisations/invites/accept",
        json={"token": raw_token},
        headers=_auth(new_tokens),
    )
    assert accept_r.status_code == 409, accept_r.text
    assert "expired" in accept_r.json()["detail"].lower()


@pytest.mark.asyncio
async def test_10_reused_token_rejected(async_client: AsyncClient) -> None:
    """A token that was already used returns 409."""
    owner_tokens = await _create_user_and_login(async_client, "owner_inv10@test.com", "Owner Inv10")
    orgs_r = await async_client.get("/api/v1/organisations/me", headers=_auth(owner_tokens))
    org_id = orgs_r.json()[0]["id"]

    inv_r = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites",
        json={"email": "reuse10@test.com", "role": "counsellor"},
        headers=_auth(owner_tokens),
    )
    raw_token = inv_r.json()["accept_url"].split("token=")[1]

    new_tokens = await _create_user_and_login(async_client, "reuse10@test.com", "Reuse10")
    r1 = await async_client.post(
        "/api/v1/organisations/invites/accept",
        json={"token": raw_token},
        headers=_auth(new_tokens),
    )
    assert r1.status_code == 200

    r2 = await async_client.post(
        "/api/v1/organisations/invites/accept",
        json={"token": raw_token},
        headers=_auth(new_tokens),
    )
    assert r2.status_code == 409, r2.text
    assert "used" in r2.json()["detail"].lower() or "already" in r2.json()["detail"].lower()


@pytest.mark.asyncio
async def test_11_revoked_token_rejected(async_client: AsyncClient) -> None:
    """A revoked invitation token is rejected on acceptance."""
    owner_tokens = await _create_user_and_login(async_client, "owner_inv11@test.com", "Owner Inv11")
    orgs_r = await async_client.get("/api/v1/organisations/me", headers=_auth(owner_tokens))
    org_id = orgs_r.json()[0]["id"]

    inv_r = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites",
        json={"email": "revoked11@test.com", "role": "counsellor"},
        headers=_auth(owner_tokens),
    )
    invite_id = inv_r.json()["id"]
    raw_token = inv_r.json()["accept_url"].split("token=")[1]

    rev_r = await async_client.delete(
        f"/api/v1/organisations/{org_id}/invites/{invite_id}",
        headers=_auth(owner_tokens),
    )
    assert rev_r.status_code == 200, rev_r.text

    new_tokens = await _create_user_and_login(async_client, "revoked11@test.com", "Rev11")
    accept_r = await async_client.post(
        "/api/v1/organisations/invites/accept",
        json={"token": raw_token},
        headers=_auth(new_tokens),
    )
    assert accept_r.status_code == 409, accept_r.text
    assert "revoked" in accept_r.json()["detail"].lower()


@pytest.mark.asyncio
async def test_12_revocation(async_client: AsyncClient) -> None:
    """Owner can revoke a pending invitation."""
    tokens = await _create_user_and_login(async_client, "owner_inv12@test.com", "Owner Inv12")
    orgs_r = await async_client.get("/api/v1/organisations/me", headers=_auth(tokens))
    org_id = orgs_r.json()[0]["id"]

    inv_r = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites",
        json={"email": "torevoke12@test.com", "role": "counsellor"},
        headers=_auth(tokens),
    )
    invite_id = inv_r.json()["id"]

    r = await async_client.delete(
        f"/api/v1/organisations/{org_id}/invites/{invite_id}",
        headers=_auth(tokens),
    )
    assert r.status_code == 200, r.text
    assert "revoked" in r.json()["message"].lower()


@pytest.mark.asyncio
async def test_13_resend_rotates_token(async_client: AsyncClient) -> None:
    """Resend issues a new token; the old token is no longer valid."""
    owner_tokens = await _create_user_and_login(async_client, "owner_inv13@test.com", "Owner Inv13")
    orgs_r = await async_client.get("/api/v1/organisations/me", headers=_auth(owner_tokens))
    org_id = orgs_r.json()[0]["id"]

    inv_r = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites",
        json={"email": "resend13@test.com", "role": "counsellor"},
        headers=_auth(owner_tokens),
    )
    invite_id = inv_r.json()["id"]
    old_raw_token = inv_r.json()["accept_url"].split("token=")[1]

    resend_r = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites/{invite_id}/resend",
        headers=_auth(owner_tokens),
    )
    assert resend_r.status_code == 200, resend_r.text
    new_raw_token = resend_r.json()["accept_url"].split("token=")[1]

    assert new_raw_token != old_raw_token

    new_tokens = await _create_user_and_login(async_client, "resend13@test.com", "Resend13")
    r_old = await async_client.post(
        "/api/v1/organisations/invites/accept",
        json={"token": old_raw_token},
        headers=_auth(new_tokens),
    )
    assert r_old.status_code in (404, 409), f"Old token should be invalid, got {r_old.status_code}"

    r_new = await async_client.post(
        "/api/v1/organisations/invites/accept",
        json={"token": new_raw_token},
        headers=_auth(new_tokens),
    )
    assert r_new.status_code == 200, r_new.text


@pytest.mark.asyncio
async def test_14_list_invites(async_client: AsyncClient) -> None:
    """Members can list pending invitations for their organisation."""
    tokens = await _create_user_and_login(async_client, "owner_inv14@test.com", "Owner Inv14")
    orgs_r = await async_client.get("/api/v1/organisations/me", headers=_auth(tokens))
    org_id = orgs_r.json()[0]["id"]

    for i in range(3):
        await async_client.post(
            f"/api/v1/organisations/{org_id}/invites",
            json={"email": f"listed{i}_14@test.com", "role": "counsellor"},
            headers=_auth(tokens),
        )

    r = await async_client.get(
        f"/api/v1/organisations/{org_id}/invites",
        headers=_auth(tokens),
    )
    assert r.status_code == 200, r.text
    invites = r.json()
    assert len(invites) >= 3
    for inv in invites:
        assert "token" not in inv
        assert inv["status"] == "pending"


@pytest.mark.asyncio
async def test_15_role_assigned_on_acceptance(async_client: AsyncClient) -> None:
    """The role specified in the invitation is correctly assigned on acceptance."""
    owner_tokens = await _create_user_and_login(async_client, "owner_inv15@test.com", "Owner Inv15")
    orgs_r = await async_client.get("/api/v1/organisations/me", headers=_auth(owner_tokens))
    org_id = orgs_r.json()[0]["id"]

    # Upgrade to growth plan so we can add 3 additional members beyond starter's 3-seat limit
    await async_client.patch(
        f"/api/v1/organisations/{org_id}/plan",
        json={"plan": "growth"},
        headers=_auth(owner_tokens),
    )

    for role in ("counsellor", "auditor", "admission_manager"):
        email = f"{role}_role15@test.com"
        inv_r = await async_client.post(
            f"/api/v1/organisations/{org_id}/invites",
            json={"email": email, "role": role},
            headers=_auth(owner_tokens),
        )
        assert inv_r.status_code == 201, inv_r.text
        raw_token = inv_r.json()["accept_url"].split("token=")[1]
        user_tokens = await _create_user_and_login(async_client, email, f"User {role}")

        accept_r = await async_client.post(
            "/api/v1/organisations/invites/accept",
            json={"token": raw_token},
            headers=_auth(user_tokens),
        )
        assert accept_r.status_code == 200, f"Failed for role {role}: {accept_r.text}"
        assert accept_r.json()["role"] == role, f"Role mismatch for {role}"


@pytest.mark.asyncio
async def test_16_audit_logs_recorded(async_client: AsyncClient, db_session: AsyncSession) -> None:
    """Audit log entries are recorded for invite creation, resend, revoke, and acceptance."""
    owner_tokens = await _create_user_and_login(async_client, "owner_inv16@test.com", "Owner Inv16")
    orgs_r = await async_client.get("/api/v1/organisations/me", headers=_auth(owner_tokens))
    org_id = orgs_r.json()[0]["id"]

    # 1. Create
    r1 = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites",
        json={"email": "audit1_16@test.com", "role": "counsellor"},
        headers=_auth(owner_tokens),
    )
    inv1_id = r1.json()["id"]

    # 2. Resend
    r2 = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites/{inv1_id}/resend",
        headers=_auth(owner_tokens),
    )
    raw_token = r2.json()["accept_url"].split("token=")[1]

    # 3. Accept
    u_tokens = await _create_user_and_login(async_client, "audit1_16@test.com", "Audit1")
    await async_client.post(
        "/api/v1/organisations/invites/accept",
        json={"token": raw_token},
        headers=_auth(u_tokens),
    )

    # 4. Create + Revoke
    r3 = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites",
        json={"email": "audit2_16@test.com", "role": "auditor"},
        headers=_auth(owner_tokens),
    )
    inv3_id = r3.json()["id"]
    await async_client.delete(
        f"/api/v1/organisations/{org_id}/invites/{inv3_id}",
        headers=_auth(owner_tokens),
    )

    import uuid
    res = await db_session.execute(
        select(AuditLog.action).where(
            AuditLog.organisation_id == uuid.UUID(org_id),
            AuditLog.resource_type == "organisation_invite",
        )
    )
    actions = {row[0] for row in res.all()}
    assert {"invite_created", "invite_resent", "invite_accepted", "invite_revoked"}.issubset(actions)


@pytest.mark.asyncio
async def test_17_existing_member_cannot_be_reinvited(async_client: AsyncClient) -> None:
    """Inviting an email that is already an active member returns HTTP 409."""
    owner_tokens = await _create_user_and_login(async_client, "owner_inv17@test.com", "Owner Inv17")
    orgs_r = await async_client.get("/api/v1/organisations/me", headers=_auth(owner_tokens))
    org_id = orgs_r.json()[0]["id"]

    # Owner tries to invite themselves (already an active member)
    r = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites",
        json={"email": "owner_inv17@test.com", "role": "counsellor"},
        headers=_auth(owner_tokens),
    )
    assert r.status_code == 409, r.text
    assert "already an active member" in r.json()["detail"].lower()


@pytest.mark.asyncio
async def test_18_email_provider_failure_reported_honestly(
    async_client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """When email provider fails, API sets email_sent=False and persists delivery_status='failed'."""
    from app.core.email import BaseEmailProvider, EmailDeliveryError

    class FailingProvider(BaseEmailProvider):
        async def send_invitation(
            self,
            to_email: str,
            inviter_name: str,
            org_name: str,
            role: str,
            accept_url: str,
            idempotency_key: str | None = None,
        ) -> bool:
            raise EmailDeliveryError("SMTP connection refused")

    monkeypatch.setattr("app.api.v1.organisations.get_email_provider", lambda: FailingProvider())

    owner_tokens = await _create_user_and_login(async_client, "owner_inv18@test.com", "Owner Inv18")
    orgs_r = await async_client.get("/api/v1/organisations/me", headers=_auth(owner_tokens))
    org_id = orgs_r.json()[0]["id"]

    r = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites",
        json={"email": "fail18@test.com", "role": "counsellor"},
        headers=_auth(owner_tokens),
    )
    assert r.status_code == 201, r.text
    data = r.json()
    assert data["email_sent"] is False
    assert "could not be confirmed" in data["message"].lower()

    list_r = await async_client.get(
        f"/api/v1/organisations/{org_id}/invites",
        headers=_auth(owner_tokens),
    )
    assert list_r.status_code == 200
    inv = list_r.json()[0]
    assert inv["delivery_status"] == "failed"
    assert inv["delivery_error"] is not None


@pytest.mark.asyncio
async def test_19_smtp_retry_succeeds_after_transient_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """SmtpEmailProvider retries transient failures and succeeds on subsequent attempt."""
    from app.core.email import SmtpEmailProvider

    attempts = {"count": 0}

    class FakeSMTP:
        def __init__(self, host: str, port: int, timeout: int = 10) -> None:
            pass

        def __enter__(self) -> "FakeSMTP":
            return self

        def __exit__(self, *args: Any) -> bool:
            return False

        def ehlo(self) -> None:
            pass

        def starttls(self) -> None:
            pass

        def sendmail(self, from_addr: str, to_addrs: list[str], msg: str) -> None:
            attempts["count"] += 1
            if attempts["count"] < 2:
                raise ConnectionResetError("Transient network blip")

    monkeypatch.setattr("app.core.email.smtplib.SMTP", FakeSMTP)
    provider = SmtpEmailProvider()
    ok = await provider.send_invitation(
        to_email="retry@test.com",
        inviter_name="Owner",
        org_name="Apex",
        role="counsellor",
        accept_url="http://localhost:3000/invite/accept?token=abc",
    )
    assert ok is True
    assert attempts["count"] == 2


@pytest.mark.asyncio
async def test_20_resend_provider_success_and_retry(monkeypatch: pytest.MonkeyPatch) -> None:
    """ResendEmailProvider retries 5xx once and succeeds on 200 without logging secrets."""
    from app.core.config import settings
    from app.core.email import ResendEmailProvider

    monkeypatch.setattr(settings, "RESEND_API_KEY", "re_test_dummy_key")
    monkeypatch.setattr(settings, "RESEND_FROM_ADDRESS", "LeadPilot <noreply@test.com>")

    calls = {"count": 0}

    async def fake_post(
        self: httpx.AsyncClient,
        url: str,
        json: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        calls["count"] += 1
        assert headers is not None
        assert headers["Authorization"] == "Bearer re_test_dummy_key"
        assert headers["Idempotency-Key"] == "invite-test-123"
        if calls["count"] == 1:
            return httpx.Response(503, text="Service Unavailable")
        return httpx.Response(200, json={"id": "email_123"})

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)
    provider = ResendEmailProvider()
    ok = await provider.send_invitation(
        to_email="resend_ok@test.com",
        inviter_name="Owner",
        org_name="Apex",
        role="counsellor",
        accept_url="http://localhost:3000/invite/accept?token=tok",
        idempotency_key="invite-test-123",
    )
    assert ok is True
    assert calls["count"] == 2


@pytest.mark.asyncio
async def test_21_resend_provider_4xx_fails_fast_and_reports_honestly(
    async_client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Resend 401/422 fails fast without retries and API reports email_sent=False."""
    from app.core.config import settings

    monkeypatch.setattr(settings, "EMAIL_PROVIDER", "resend")
    monkeypatch.setattr(settings, "RESEND_API_KEY", "re_bad_key")

    calls = {"count": 0}
    orig_post = httpx.AsyncClient.post

    async def fake_post(self: httpx.AsyncClient, url: str | httpx.URL, **kwargs: Any) -> httpx.Response:
        if "api.resend.com" in str(url):
            calls["count"] += 1
            return httpx.Response(401, json={"message": "Invalid API key"})
        return await orig_post(self, url, **kwargs)

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)

    owner_tokens = await _create_user_and_login(async_client, "owner_res21@test.com", "Owner Res21")
    orgs_r = await async_client.get("/api/v1/organisations/me", headers=_auth(owner_tokens))
    org_id = orgs_r.json()[0]["id"]

    r = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites",
        json={"email": "fail_res21@test.com", "role": "counsellor"},
        headers=_auth(owner_tokens),
    )
    assert r.status_code == 201, r.text
    assert r.json()["email_sent"] is False
    assert calls["count"] == 1


async def test_22_supabase_database_url_normalization(monkeypatch: pytest.MonkeyPatch) -> None:
    """Supabase postgres:// and ?sslmode=require URLs normalize safely for asyncpg & psycopg2."""
    from app.core.config import Settings

    s = Settings(
        DATABASE_URL="postgres://postgres.ref:pw@aws-0-ap-south-1.pooler.supabase.com:5432/postgres?sslmode=require",
        DATABASE_URL_SYNC="postgres://postgres:pw@db.ref.supabase.co:5432/postgres?sslmode=require",
    )
    assert s.async_database_url.startswith("postgresql+asyncpg://")
    assert "sslmode=" not in s.async_database_url
    assert s.async_ssl_required is True
    assert s.sync_database_url.startswith("postgresql+psycopg2://")


async def test_23_resend_idempotency_keys_across_invite_resend_and_retries(
    async_client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    Verify per-operation Resend Idempotency-Key semantics:
    - Initial invite retry after timeout reuses the exact same key and payload.
    - Resend retry after timeout reuses the exact same key and payload.
    - Each intentional resend receives a distinct key, even for the same invite chain.
    """
    from app.core.config import settings

    monkeypatch.setattr(settings, "EMAIL_PROVIDER", "resend")
    monkeypatch.setattr(settings, "RESEND_API_KEY", "re_test_idem_key")
    monkeypatch.setattr(settings, "RESEND_FROM_ADDRESS", "LeadPilot <noreply@test.com>")

    recorded: list[tuple[str | None, dict[str, Any] | None]] = []
    attempt_in_op = {"n": 0}
    orig_post = httpx.AsyncClient.post

    async def fake_post(self: httpx.AsyncClient, url: str | httpx.URL, **kwargs: Any) -> httpx.Response:
        if "api.resend.com" in str(url):
            headers = kwargs.get("headers") or {}
            payload = kwargs.get("json")
            recorded.append((headers.get("Idempotency-Key"), payload))
            attempt_in_op["n"] += 1
            if attempt_in_op["n"] == 1:
                raise httpx.ReadTimeout("Simulated network timeout")
            return httpx.Response(200, json={"id": f"email_{len(recorded)}"})
        return await orig_post(self, url, **kwargs)

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)

    owner_tokens = await _create_user_and_login(async_client, "owner_idem23@test.com", "Owner Idem23")
    orgs_r = await async_client.get("/api/v1/organisations/me", headers=_auth(owner_tokens))
    org_id = orgs_r.json()[0]["id"]

    # 1. Initial invite (timeout on attempt 1, succeeds on attempt 2)
    r1 = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites",
        json={"email": "idem23@test.com", "role": "counsellor"},
        headers=_auth(owner_tokens),
    )
    assert r1.status_code == 201, r1.text
    assert r1.json()["email_sent"] is True
    assert len(recorded) == 2
    initial_key_a, initial_payload_a = recorded[0]
    initial_key_b, initial_payload_b = recorded[1]
    assert initial_key_a is not None
    assert initial_key_a.startswith("invite-send-")
    assert initial_key_a == initial_key_b
    assert initial_payload_a == initial_payload_b

    # 2. First resend (timeout on attempt 1, succeeds on attempt 2)
    attempt_in_op["n"] = 0
    invite_id_1 = r1.json()["id"]
    r2 = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites/{invite_id_1}/resend",
        headers=_auth(owner_tokens),
    )
    assert r2.status_code == 200, r2.text
    assert r2.json()["email_sent"] is True
    assert len(recorded) == 4
    resend1_key_a, resend1_payload_a = recorded[2]
    resend1_key_b, resend1_payload_b = recorded[3]
    assert resend1_key_a is not None
    assert resend1_key_a.startswith("invite-resend-")
    assert resend1_key_a == resend1_key_b
    assert resend1_payload_a == resend1_payload_b
    assert resend1_key_a != initial_key_a

    # 3. Second intentional resend gets yet another distinct key
    attempt_in_op["n"] = 0
    invite_id_2 = r2.json()["id"]
    r3 = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites/{invite_id_2}/resend",
        headers=_auth(owner_tokens),
    )
    assert r3.status_code == 200, r3.text
    assert r3.json()["email_sent"] is True
    assert len(recorded) == 6
    resend2_key_a, resend2_payload_a = recorded[4]
    resend2_key_b, resend2_payload_b = recorded[5]
    assert resend2_key_a is not None
    assert resend2_key_a.startswith("invite-resend-")
    assert resend2_key_a == resend2_key_b
    assert resend2_payload_a == resend2_payload_b
    assert resend2_key_a not in (initial_key_a, resend1_key_a)


async def test_24_persisted_delivery_idempotency_key_survives_restart_retry(
    async_client: AsyncClient, db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Operation idempotency key is persisted on OrganisationInvite so restart retries reuse it."""
    import uuid as uuid_lib
    from app.api.v1.organisations import _dispatch_invite_email
    from app.core.config import settings

    monkeypatch.setattr(settings, "EMAIL_PROVIDER", "resend")
    monkeypatch.setattr(settings, "RESEND_API_KEY", "re_test_idem_persist")
    monkeypatch.setattr(settings, "RESEND_FROM_ADDRESS", "LeadPilot <noreply@test.com>")

    keys_seen: list[str | None] = []
    orig_post = httpx.AsyncClient.post

    async def fake_post(self: httpx.AsyncClient, url: str | httpx.URL, **kwargs: Any) -> httpx.Response:
        if "api.resend.com" in str(url):
            headers = kwargs.get("headers") or {}
            keys_seen.append(headers.get("Idempotency-Key"))
            return httpx.Response(200, json={"id": "email_persist"})
        return await orig_post(self, url, **kwargs)

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)

    owner_tokens = await _create_user_and_login(async_client, "owner_idem24@test.com", "Owner Idem24")
    orgs_r = await async_client.get("/api/v1/organisations/me", headers=_auth(owner_tokens))
    org_id = orgs_r.json()[0]["id"]

    r = await async_client.post(
        f"/api/v1/organisations/{org_id}/invites",
        json={"email": "persist24@test.com", "role": "counsellor"},
        headers=_auth(owner_tokens),
    )
    assert r.status_code == 201, r.text
    invite_uuid = uuid_lib.UUID(r.json()["id"])

    res = await db_session.execute(
        select(OrganisationInvite).where(OrganisationInvite.id == invite_uuid)
    )
    inv = res.scalar_one()
    assert inv.delivery_idempotency_key is not None
    assert keys_seen == [inv.delivery_idempotency_key]

    # Simulate a process-restart re-dispatch of the same persisted invite operation
    ok, err = await _dispatch_invite_email(
        db=db_session,
        inviter_id=inv.invited_by_id,
        org_id=inv.organisation_id,
        to_email=inv.email,
        role=inv.role,
        accept_url=r.json()["accept_url"],
        idempotency_key=inv.delivery_idempotency_key,
    )
    assert ok is True
    assert err is None
    assert keys_seen == [inv.delivery_idempotency_key, inv.delivery_idempotency_key]
