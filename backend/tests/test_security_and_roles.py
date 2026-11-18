from __future__ import annotations

import uuid
import pytest
from httpx import AsyncClient

from app.core.security import create_access_token, create_refresh_token, verify_token


async def register_org(client: AsyncClient, email: str, org_name: str) -> dict:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "securepassword123",
            "full_name": "Security Director",
            "organisation_name": org_name,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def auth_headers(tokens: dict) -> dict:
    return {"Authorization": f"Bearer {tokens['access_token']}"}


@pytest.mark.asyncio
async def test_viewer_role_read_only_protection(async_client: AsyncClient):
    tokens_owner = await register_org(async_client, "owner_sec@example.com", "Security Academy")
    headers_owner = auth_headers(tokens_owner)
    claims = verify_token(tokens_owner["access_token"])
    real_org_id = claims["org"]

    viewer_id = str(uuid.uuid4())
    viewer_token = create_access_token(
        user_id=viewer_id,
        organisation_id=real_org_id,
        role="viewer",
    )
    viewer_headers = {"Authorization": f"Bearer {viewer_token}"}

    # 1. Viewer can read leads and reports
    view_leads = await async_client.get("/api/v1/leads", headers=viewer_headers)
    assert view_leads.status_code == 200

    view_reports = await async_client.get("/api/v1/reports/executive", headers=viewer_headers)
    assert view_reports.status_code == 200

    # 2. Viewer is FORBIDDEN from creating a lead (requires super_admin, owner, admission_manager, counsellor)
    create_lead_attempt = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "ShouldFail", "phone": "9840111222"},
        headers=viewer_headers,
    )
    assert create_lead_attempt.status_code == 403

    # 3. Viewer is FORBIDDEN from importing CSV
    import_attempt = await async_client.post(
        "/api/v1/leads/import-csv",
        headers=viewer_headers,
    )
    assert import_attempt.status_code == 403

    # 4. Viewer is FORBIDDEN from generating AI messages
    ai_attempt = await async_client.post(
        "/api/v1/ai/generate",
        json={"lead_id": str(uuid.uuid4()), "prompt_template": "Welcome"},
        headers=viewer_headers,
    )
    assert ai_attempt.status_code == 403


@pytest.mark.asyncio
async def test_counsellor_scoping_unassigned_lead_transition_rejected(async_client: AsyncClient):
    tokens_owner = await register_org(async_client, "owner_scope@example.com", "Scope Academy")
    headers_owner = auth_headers(tokens_owner)
    claims = verify_token(tokens_owner["access_token"])
    org_id = claims["org"]

    # Create lead unassigned (assigned_to_id is None)
    lead_res = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "UnassignedStudent", "phone": "9840999888"},
        headers=headers_owner,
    )
    lead_id = lead_res.json()["id"]

    # Counsellor token
    counsellor_id = str(uuid.uuid4())
    counsellor_token = create_access_token(
        user_id=counsellor_id,
        organisation_id=org_id,
        role="counsellor",
    )
    counsellor_headers = {"Authorization": f"Bearer {counsellor_token}"}

    # Counsellor tries to transition an unassigned lead -> must fail with 403
    trans_res = await async_client.post(
        "/api/v1/pipeline/transition",
        json={"lead_id": lead_id, "to_stage": "Contacted"},
        headers=counsellor_headers,
    )
    assert trans_res.status_code == 403
    assert "Counsellor can only transition assigned leads" in trans_res.json()["detail"]


@pytest.mark.asyncio
async def test_invalid_and_expired_jwt_handling(async_client: AsyncClient):
    # Missing token -> 401
    res1 = await async_client.get("/api/v1/leads")
    assert res1.status_code == 401

    # Malformed token -> 401
    res2 = await async_client.get(
        "/api/v1/leads",
        headers={"Authorization": "Bearer not.a.valid.jwt.token"},
    )
    assert res2.status_code == 401

    # Token with wrong type (e.g. refresh token instead of access token) -> 401
    refresh_token = create_refresh_token(user_id=str(uuid.uuid4()))
    res3 = await async_client.get(
        "/api/v1/leads",
        headers={"Authorization": f"Bearer {refresh_token}"},
    )
    assert res3.status_code == 401
