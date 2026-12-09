from __future__ import annotations

import io
import uuid
import pytest
from httpx import AsyncClient


async def register_org(client: AsyncClient, email: str, org_name: str) -> dict:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "securepassword123",
            "full_name": "Test Manager",
            "organisation_name": org_name,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def auth_headers(tokens: dict) -> dict:
    return {"Authorization": f"Bearer {tokens['access_token']}"}


@pytest.mark.asyncio
async def test_create_lead_success(async_client: AsyncClient):
    tokens = await register_org(async_client, "lead_owner@example.com", "Apex Coaching")
    headers = auth_headers(tokens)

    lead_data = {
        "first_name": "Rahul",
        "last_name": "Sharma",
        "email": "rahul.sharma@example.com",
        "phone": "+91 98765 43210",
        "course_of_interest": "NEET Crash Course",
        "source": "Website Enquiry",
        "priority": "Hot",
        "score": 85,
    }
    resp = await async_client.post("/api/v1/leads", json=lead_data, headers=headers)
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["first_name"] == "Rahul"
    assert data["phone"] == "+91 98765 43210"
    assert data["priority"] == "Hot"
    assert data["status"] == "New Enquiry"
    assert "id" in data


@pytest.mark.asyncio
async def test_duplicate_detection_phone(async_client: AsyncClient):
    tokens = await register_org(async_client, "dup_owner@example.com", "Brilliant Academy")
    headers = auth_headers(tokens)

    lead_data = {
        "first_name": "Priya",
        "last_name": "Rajan",
        "email": "priya@example.com",
        "phone": "9840123456",
        "course_of_interest": "JEE Advanced",
    }
    # Create first
    resp1 = await async_client.post("/api/v1/leads", json=lead_data, headers=headers)
    assert resp1.status_code == 201

    # Pre-check endpoint
    check_resp = await async_client.post(
        "/api/v1/leads/check-duplicates",
        json={"phone": "+91 98401 23456"},  # Formatted variant of same phone
        headers=headers,
    )
    assert check_resp.status_code == 200
    assert check_resp.json()["has_duplicate"] is True
    assert "phone" in check_resp.json()["duplicate_by"]

    # Try creating second without allow_duplicate -> 409 Conflict
    dup_data = {
        "first_name": "Priya",
        "last_name": "R",
        "email": "other_priya@example.com",
        "phone": "09840123456",  # Same phone with leading 0
    }
    resp2 = await async_client.post("/api/v1/leads", json=dup_data, headers=headers)
    assert resp2.status_code == 409
    assert "already exists" in resp2.json()["detail"]


@pytest.mark.asyncio
async def test_duplicate_override_flag(async_client: AsyncClient):
    tokens = await register_org(async_client, "dup_override@example.com", "Pinnacle Institute")
    headers = auth_headers(tokens)

    lead_data = {
        "first_name": "Suresh",
        "phone": "9944112233",
        "email": "suresh@example.com",
    }
    resp1 = await async_client.post("/api/v1/leads", json=lead_data, headers=headers)
    assert resp1.status_code == 201

    # Create second with allow_duplicate=true
    resp2 = await async_client.post(
        "/api/v1/leads?allow_duplicate=true",
        json=lead_data,
        headers=headers,
    )
    assert resp2.status_code == 201
    assert resp2.json()["id"] != resp1.json()["id"]


@pytest.mark.asyncio
async def test_list_and_filter_leads(async_client: AsyncClient):
    tokens = await register_org(async_client, "filter_owner@example.com", "Newton Classes")
    headers = auth_headers(tokens)

    # Create 3 leads
    await async_client.post(
        "/api/v1/leads",
        json={"first_name": "Anita", "phone": "9111111111", "status": "Interested", "priority": "Hot", "course_of_interest": "Physics"},
        headers=headers,
    )
    await async_client.post(
        "/api/v1/leads",
        json={"first_name": "Bala", "phone": "9222222222", "status": "New Enquiry", "priority": "Warm", "course_of_interest": "Chemistry"},
        headers=headers,
    )
    await async_client.post(
        "/api/v1/leads",
        json={"first_name": "Chitra", "phone": "9333333333", "status": "Contacted", "priority": "Cold", "course_of_interest": "Mathematics"},
        headers=headers,
    )

    # Filter by status
    res_status = await async_client.get("/api/v1/leads?status=Interested", headers=headers)
    assert res_status.status_code == 200
    assert len(res_status.json()["items"]) == 1
    assert res_status.json()["items"][0]["first_name"] == "Anita"

    # Search by name query
    res_search = await async_client.get("/api/v1/leads?search=Bala", headers=headers)
    assert res_search.status_code == 200
    assert len(res_search.json()["items"]) == 1
    assert res_search.json()["items"][0]["first_name"] == "Bala"

    # Search by phone query
    res_phone = await async_client.get("/api/v1/leads?search=93333", headers=headers)
    assert res_phone.status_code == 200
    assert len(res_phone.json()["items"]) == 1
    assert res_phone.json()["items"][0]["first_name"] == "Chitra"


@pytest.mark.asyncio
async def test_lead_counsellor_assignment_and_role_scoping(async_client: AsyncClient):
    owner_tokens = await register_org(async_client, "manager@academy.com", "Oxford Institute")
    me_resp = await async_client.get("/api/v1/organisations", headers=auth_headers(owner_tokens))
    org_id = me_resp.json()[0]["id"]

    # Invite a counsellor
    invite_resp = await async_client.post(
        f"/api/v1/organisations/{org_id}/invite",
        json={"email": "counsellor1@academy.com", "role": "counsellor"},
        headers=auth_headers(owner_tokens),
    )
    assert invite_resp.status_code == 201
    token_str = invite_resp.json()["token"]

    # Register the counsellor user
    counsellor_reg = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "counsellor1@academy.com",
            "password": "counsellorpass123",
            "full_name": "Counsellor Devi",
            "organisation_name": "Temp Org",
        },
    )
    assert counsellor_reg.status_code == 201
    counsellor_tokens = counsellor_reg.json()
    counsellor_user_id = counsellor_tokens["user"]["id"]

    # Accept the invite into Oxford Institute
    accept_resp = await async_client.post(
        f"/api/v1/organisations/{org_id}/accept-invite",
        json={"token": token_str},
        headers=auth_headers(counsellor_tokens),
    )
    assert accept_resp.status_code == 200

    # Re-login counsellor targeted to Oxford Institute
    login_resp = await async_client.post(
        f"/api/v1/auth/login?organisation_id={org_id}",
        json={"email": "counsellor1@academy.com", "password": "counsellorpass123"},
    )
    assert login_resp.status_code == 200
    counsellor_tokens = login_resp.json()

    # Create 2 leads as owner: one assigned to counsellor, one unassigned
    lead1_resp = await async_client.post(
        "/api/v1/leads",
        json={
            "first_name": "Assigned Student",
            "phone": "9811122233",
            "assigned_to_id": counsellor_user_id,
        },
        headers=auth_headers(owner_tokens),
    )
    assert lead1_resp.status_code == 201
    lead1_id = lead1_resp.json()["id"]

    lead2_resp = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "Unassigned Student", "phone": "9844455566"},
        headers=auth_headers(owner_tokens),
    )
    assert lead2_resp.status_code == 201
    lead2_id = lead2_resp.json()["id"]

    # Counsellor lists leads: must only see lead1
    counsellor_headers = auth_headers(counsellor_tokens)
    c_list = await async_client.get("/api/v1/leads", headers=counsellor_headers)
    assert c_list.status_code == 200
    items = c_list.json()["items"]
    assert len(items) == 1
    assert items[0]["id"] == lead1_id

    # Counsellor attempts to view lead2 directly -> 403 Forbidden
    c_view2 = await async_client.get(f"/api/v1/leads/{lead2_id}", headers=counsellor_headers)
    assert c_view2.status_code == 403


@pytest.mark.asyncio
async def test_tenant_isolation_leads(async_client: AsyncClient):
    tokens_a = await register_org(async_client, "org_a_lead@example.com", "Institute A")
    tokens_b = await register_org(async_client, "org_b_lead@example.com", "Institute B")

    # Org A creates a lead
    resp_a = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "Student A", "phone": "9000000001"},
        headers=auth_headers(tokens_a),
    )
    assert resp_a.status_code == 201
    lead_a_id = resp_a.json()["id"]

    # Org B attempts to read Org A's lead -> 403 Forbidden
    resp_b_read = await async_client.get(
        f"/api/v1/leads/{lead_a_id}",
        headers=auth_headers(tokens_b),
    )
    assert resp_b_read.status_code == 403

    # Org B attempts to update Org A's lead -> 403 Forbidden
    resp_b_update = await async_client.patch(
        f"/api/v1/leads/{lead_a_id}",
        json={"first_name": "Hacked"},
        headers=auth_headers(tokens_b),
    )
    assert resp_b_update.status_code == 403


@pytest.mark.asyncio
async def test_csv_import_leads(async_client: AsyncClient):
    tokens = await register_org(async_client, "csv_owner@example.com", "Elite Academy")
    headers = auth_headers(tokens)

    csv_data = """name,phone,email,course
Deepak Kumar,9876500001,deepak@example.com,Data Science
Meera Nair,9876500002,meera@example.com,AI Engineering
Deepak Kumar,9876500001,deepak2@example.com,Duplicate Phone
Invalid Row,,no_phone@example.com,Web Dev
"""
    files = {"file": ("students.csv", csv_data.encode("utf-8"), "text/csv")}
    resp = await async_client.post(
        "/api/v1/leads/import-csv",
        files=files,
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    res = resp.json()
    assert res["total_rows"] == 4
    assert res["imported_count"] == 2
    assert res["skipped_duplicates_count"] == 1
    assert res["failed_count"] == 1


@pytest.mark.asyncio
async def test_activity_timeline_recorded(async_client: AsyncClient):
    tokens = await register_org(async_client, "timeline_owner@example.com", "Vidyalayam")
    headers = auth_headers(tokens)

    # 1. Create lead
    lead_resp = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "Kavitha", "phone": "9812398123", "course_of_interest": "Banking"},
        headers=headers,
    )
    lead_id = lead_resp.json()["id"]

    # 2. Update lead status
    await async_client.patch(
        f"/api/v1/leads/{lead_id}",
        json={"status": "Contacted", "notes": "Parent called, interested in morning batch"},
        headers=headers,
    )

    # 3. Fetch activities
    act_resp = await async_client.get(f"/api/v1/leads/{lead_id}/activities", headers=headers)
    assert act_resp.status_code == 200
    activities = act_resp.json()
    assert len(activities) >= 2
    activity_types = [a["activity_type"] for a in activities]
    assert "lead_created" in activity_types
    assert "lead_updated" in activity_types


@pytest.mark.asyncio
async def test_csv_import_validation_and_size_limit(async_client: AsyncClient) -> None:
    tokens = await register_org(async_client, "csv_limit@example.com", "Limit Academy")
    headers = auth_headers(tokens)

    # Reject non-.csv extension
    bad_ext = await async_client.post(
        "/api/v1/leads/import-csv",
        files={"file": ("students.txt", b"name,phone\nA,9876543210", "text/plain")},
        headers=headers,
    )
    assert bad_ext.status_code == 400

    # Reject empty CSV
    empty_csv = await async_client.post(
        "/api/v1/leads/import-csv",
        files={"file": ("empty.csv", b"   \n", "text/csv")},
        headers=headers,
    )
    assert empty_csv.status_code == 400

    # Reject oversized CSV (> 5 MB)
    oversized = b"name,phone\n" + (b"Student,9876543210\n" * 300000)
    too_big = await async_client.post(
        "/api/v1/leads/import-csv",
        files={"file": ("huge.csv", oversized, "text/csv")},
        headers=headers,
    )
    assert too_big.status_code == 413
