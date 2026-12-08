from __future__ import annotations

import uuid
import pytest
from httpx import AsyncClient


async def register_org(client: AsyncClient, email: str, org_name: str) -> dict:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "securepassword123",
            "full_name": "Admission Counsellor",
            "organisation_name": org_name,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def auth_headers(tokens: dict) -> dict:
    return {"Authorization": f"Bearer {tokens['access_token']}"}


@pytest.mark.asyncio
async def test_generate_message_english(async_client: AsyncClient):
    tokens = await register_org(async_client, "ai_en_owner@example.com", "Apex Coaching")
    headers = auth_headers(tokens)

    # 1. Create lead
    lead_res = await async_client.post(
        "/api/v1/leads",
        json={
            "first_name": "Siddharth",
            "last_name": "Menon",
            "phone": "9876540001",
            "course_of_interest": "IIT-JEE 2-Year Program",
        },
        headers=headers,
    )
    assert lead_res.status_code == 201
    lead_id = lead_res.json()["id"]

    # 2. Generate English follow-up
    gen_res = await async_client.post(
        "/api/v1/ai/generate",
        json={
            "lead_id": lead_id,
            "language": "en",
            "channel": "whatsapp",
            "objective": "counselling_invite",
        },
        headers=headers,
    )
    assert gen_res.status_code == 201, gen_res.text
    data = gen_res.json()
    assert "Siddharth" in data["generated_content"]
    assert "IIT-JEE" in data["generated_content"]
    assert data["language"] == "en"
    assert data["channel"] == "whatsapp"
    assert data["is_approved"] is False  # Must require human approval


@pytest.mark.asyncio
async def test_generate_message_tamil(async_client: AsyncClient):
    tokens = await register_org(async_client, "ai_ta_owner@example.com", "Tamilselvam Academy")
    headers = auth_headers(tokens)

    lead_res = await async_client.post(
        "/api/v1/leads",
        json={
            "first_name": "Karthik",
            "phone": "9876540002",
            "course_of_interest": "NEET Crash Course",
        },
        headers=headers,
    )
    lead_id = lead_res.json()["id"]

    # Generate Tamil follow-up
    gen_res = await async_client.post(
        "/api/v1/ai/generate",
        json={
            "lead_id": lead_id,
            "language": "ta",
            "channel": "whatsapp",
            "objective": "counselling_invite",
        },
        headers=headers,
    )
    assert gen_res.status_code == 201, gen_res.text
    data = gen_res.json()
    assert "வணக்கம்" in data["generated_content"]  # Proper Tamil greeting
    assert "Karthik" in data["generated_content"]
    assert "NEET Crash Course" in data["generated_content"]
    assert data["language"] == "ta"
    assert data["is_approved"] is False


@pytest.mark.asyncio
async def test_human_edit_and_approval_workflow(async_client: AsyncClient):
    tokens = await register_org(async_client, "ai_workflow_owner@example.com", "St. Jude Institute")
    headers = auth_headers(tokens)

    lead_res = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "Revathi", "phone": "9876540003", "course_of_interest": "B.Com CA"},
        headers=headers,
    )
    lead_id = lead_res.json()["id"]

    # 1. Generate
    gen_res = await async_client.post(
        "/api/v1/ai/generate",
        json={"lead_id": lead_id, "language": "en", "channel": "whatsapp", "objective": "followup"},
        headers=headers,
    )
    msg_id = gen_res.json()["id"]

    # 2. Human edits the message
    custom_text = "Hi Revathi, our admissions dean would love to speak with you tomorrow at 10 AM. Reply to confirm."
    edit_res = await async_client.patch(
        f"/api/v1/ai/messages/{msg_id}",
        json={"edited_content": custom_text},
        headers=headers,
    )
    assert edit_res.status_code == 200
    assert edit_res.json()["edited_content"] == custom_text
    assert edit_res.json()["is_approved"] is False

    # 3. Human approves the message
    appr_res = await async_client.post(
        f"/api/v1/ai/messages/{msg_id}/approve",
        headers=headers,
    )
    assert appr_res.status_code == 200
    assert appr_res.json()["is_approved"] is True
    assert appr_res.json()["approved_at"] is not None

    # 4. Verify activity recorded on lead
    act_res = await async_client.get(f"/api/v1/leads/{lead_id}/activities", headers=headers)
    types = [a["activity_type"] for a in act_res.json()]
    assert "ai_message_generated" in types
    assert "ai_message_approved" in types


@pytest.mark.asyncio
async def test_ai_usage_tracking_and_limit_enforcement(async_client: AsyncClient):
    tokens = await register_org(async_client, "ai_usage_owner@example.com", "Limit Institute")
    headers = auth_headers(tokens)

    # Check initial usage
    usage_res = await async_client.get("/api/v1/ai/usage", headers=headers)
    assert usage_res.status_code == 200
    data = usage_res.json()
    assert data["monthly_limit"] == 100  # Starter plan limit
    assert data["used_this_month"] == 0
    assert data["can_generate"] is True

    # Create lead and generate 1 message
    lead_res = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "Student A", "phone": "9876540004"},
        headers=headers,
    )
    lead_id = lead_res.json()["id"]

    await async_client.post(
        "/api/v1/ai/generate",
        json={"lead_id": lead_id, "language": "en", "channel": "whatsapp", "objective": "followup"},
        headers=headers,
    )

    # Verify usage incremented
    usage_res2 = await async_client.get("/api/v1/ai/usage", headers=headers)
    assert usage_res2.json()["used_this_month"] == 1
    assert usage_res2.json()["percent_used"] == 1.0


@pytest.mark.asyncio
async def test_communication_templates(async_client: AsyncClient):
    tokens = await register_org(async_client, "ai_tmpl_owner@example.com", "Template Academy")
    headers = auth_headers(tokens)

    # 1. Get default seeded templates
    tmpl_res = await async_client.get("/api/v1/ai/templates", headers=headers)
    assert tmpl_res.status_code == 200
    templates = tmpl_res.json()
    assert len(templates) >= 2  # Has English and Tamil system templates
    languages = [t["language"] for t in templates]
    assert "en" in languages
    assert "ta" in languages

    # 2. Create custom template
    create_res = await async_client.post(
        "/api/v1/ai/templates",
        json={
            "name": "Weekend Demo Invite",
            "category": "Counselling Invite",
            "channel": "whatsapp",
            "language": "en",
            "template_text": "Hi {{student_name}}, join our free Physics demo lecture this Saturday at {{institute_name}}!",
            "variables": ["student_name", "institute_name"],
        },
        headers=headers,
    )
    assert create_res.status_code == 201
    assert create_res.json()["name"] == "Weekend Demo Invite"


@pytest.mark.asyncio
async def test_tenant_isolation_ai(async_client: AsyncClient):
    tokens_a = await register_org(async_client, "org_a_ai@example.com", "Institute Alpha")
    tokens_b = await register_org(async_client, "org_b_ai@example.com", "Institute Beta")

    lead_a = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "Student A", "phone": "9876540005"},
        headers=auth_headers(tokens_a),
    )
    lead_a_id = lead_a.json()["id"]

    # Org A generates message
    gen_a = await async_client.post(
        "/api/v1/ai/generate",
        json={"lead_id": lead_a_id, "language": "en", "channel": "whatsapp", "objective": "followup"},
        headers=auth_headers(tokens_a),
    )
    msg_id = gen_a.json()["id"]

    # Org B attempts to generate message for Org A's lead -> 403 Forbidden
    b_gen = await async_client.post(
        "/api/v1/ai/generate",
        json={"lead_id": lead_a_id, "language": "en", "channel": "whatsapp", "objective": "followup"},
        headers=auth_headers(tokens_b),
    )
    assert b_gen.status_code == 403

    # Org B attempts to approve Org A's message -> 403 Forbidden
    b_appr = await async_client.post(
        f"/api/v1/ai/messages/{msg_id}/approve",
        headers=auth_headers(tokens_b),
    )
    assert b_appr.status_code == 403


@pytest.mark.asyncio
async def test_ai_message_generation_blocked_when_opted_out(async_client: AsyncClient):
    tokens = await register_org(async_client, "opt_out_test@example.com", "OptOut Test Institute")
    headers = auth_headers(tokens)

    # Create lead
    lead_res = await async_client.post(
        "/api/v1/leads",
        json={
            "first_name": "Rohan",
            "phone": "+919988776655",
            "course_of_interest": "B.Tech AI",
        },
        headers=headers,
    )
    assert lead_res.status_code == 201
    lead_id = lead_res.json()["id"]

    # Opt lead out
    patch_res = await async_client.patch(
        f"/api/v1/leads/{lead_id}",
        json={"is_opted_out": True},
        headers=headers,
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["is_opted_out"] is True

    # Attempt to generate message -> Should fail with 422
    gen_res = await async_client.post(
        "/api/v1/ai/generate",
        json={
            "lead_id": lead_id,
            "language": "en",
            "channel": "whatsapp",
            "objective": "followup",
        },
        headers=headers,
    )
    assert gen_res.status_code == 422
    assert "opted out" in gen_res.json()["detail"].lower()
