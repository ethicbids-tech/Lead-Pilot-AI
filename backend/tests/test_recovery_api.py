from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.activity import Activity
from app.models.followup_task import FollowupTask
from app.models.lead import Lead


async def register_org(client: AsyncClient, email: str, org_name: str) -> dict:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "securepassword123",
            "full_name": "Admission Director",
            "organisation_name": org_name,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def auth_headers(tokens: dict) -> dict:
    return {"Authorization": f"Bearer {tokens['access_token']}"}


@pytest.mark.asyncio
async def test_recovery_overview_endpoint(async_client: AsyncClient, db_session: AsyncSession):
    tokens = await register_org(async_client, "rec_overview@example.com", "Overview Academy")
    headers = auth_headers(tokens)

    # Create 2 leads
    lead1 = await async_client.post(
        "/api/v1/leads",
        json={
            "first_name": "Arun",
            "last_name": "Kumar",
            "phone": "9840111111",
            "course_of_interest": "NEET Coaching",
        },
        headers=headers,
    )
    assert lead1.status_code == 201

    lead2 = await async_client.post(
        "/api/v1/leads",
        json={
            "first_name": "Bala",
            "last_name": "Murugan",
            "phone": "9840222222",
            "course_of_interest": "JEE Advanced",
        },
        headers=headers,
    )
    assert lead2.status_code == 201

    resp = await async_client.get("/api/v1/recovery/overview", headers=headers)
    assert resp.status_code == 200
    data = resp.json()

    assert "urgent_recovery_count" in data
    assert "high_priority_count" in data
    assert "followup_due_count" in data
    assert "re_engagement_count" in data
    assert "application_recovery_count" in data
    assert "counselling_recovery_count" in data
    assert "healthy_pipeline_count" in data
    assert "total_at_risk" in data
    assert "recovery_health_score" in data
    assert "estimated_recoverable_admissions" in data
    assert data["recovery_health_score"] >= 0


@pytest.mark.asyncio
async def test_recovery_queue_filtering_and_pagination(async_client: AsyncClient, db_session: AsyncSession):
    tokens = await register_org(async_client, "rec_queue@example.com", "Queue Academy")
    headers = auth_headers(tokens)

    # Create 3 leads
    for i, name in enumerate(["Kavitha", "Deepak", "Sandhya"]):
        resp = await async_client.post(
            "/api/v1/leads",
            json={
                "first_name": name,
                "phone": f"984033333{i}",
                "course_of_interest": "MBBS Foundation" if i % 2 == 0 else "MBA Entrance",
            },
            headers=headers,
        )
        assert resp.status_code == 201

    # Fetch full queue
    resp = await async_client.get("/api/v1/recovery/queue?page=1&page_size=10", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 3
    assert len(data["items"]) == 3
    assert data["page"] == 1

    # Filter by course
    resp_filtered = await async_client.get("/api/v1/recovery/queue?course=MBBS", headers=headers)
    assert resp_filtered.status_code == 200
    data_filtered = resp_filtered.json()
    assert data_filtered["total"] == 2
    for item in data_filtered["items"]:
        assert "MBBS" in item["course"]

    # Search by student name
    resp_search = await async_client.get("/api/v1/recovery/queue?search=Deepak", headers=headers)
    assert resp_search.status_code == 200
    data_search = resp_search.json()
    assert data_search["total"] == 1
    assert data_search["items"][0]["student_name"] == "Deepak"


@pytest.mark.asyncio
async def test_recovery_lead_detail_and_recommendation(async_client: AsyncClient, db_session: AsyncSession):
    tokens = await register_org(async_client, "rec_detail@example.com", "Detail Academy")
    headers = auth_headers(tokens)

    lead_resp = await async_client.post(
        "/api/v1/leads",
        json={
            "first_name": "Meera",
            "last_name": "Nair",
            "phone": "9840444444",
            "course_of_interest": "Data Science MSc",
        },
        headers=headers,
    )
    lead_id = lead_resp.json()["id"]

    # Get recovery lead detail
    resp = await async_client.get(f"/api/v1/recovery/leads/{lead_id}", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["lead_id"] == lead_id
    assert data["student_name"] == "Meera Nair"
    assert "score_detail" in data
    assert data["score_detail"]["recovery_score"] >= 0
    assert len(data["dynamic_recommendation"]) > 0

    # Get recommendation endpoint directly
    rec_resp = await async_client.post(f"/api/v1/recovery/leads/{lead_id}/recommendation", headers=headers)
    assert rec_resp.status_code == 200
    rec_data = rec_resp.json()
    assert rec_data["lead_id"] == lead_id
    assert rec_data["is_eligible_for_outreach"] is True
    assert "dynamic_recommendation" in rec_data

    # 404 for unknown lead
    fake_id = uuid.uuid4()
    bad_resp = await async_client.get(f"/api/v1/recovery/leads/{fake_id}", headers=headers)
    assert bad_resp.status_code == 404


@pytest.mark.asyncio
async def test_recovery_actions_and_opt_out_enforcement(async_client: AsyncClient, db_session: AsyncSession):
    tokens = await register_org(async_client, "rec_actions@example.com", "Action Academy")
    headers = auth_headers(tokens)

    lead_resp = await async_client.post(
        "/api/v1/leads",
        json={
            "first_name": "Siddharth",
            "phone": "9840555555",
            "course_of_interest": "B.Tech Computer Science",
        },
        headers=headers,
    )
    lead_id = lead_resp.json()["id"]

    # 1. Action: Schedule Followup
    sched_resp = await async_client.post(
        f"/api/v1/recovery/leads/{lead_id}/actions",
        json={
            "action_type": "schedule_followup",
            "followup_title": "Call candidate regarding lab infrastructure",
            "followup_type": "Admission Recovery Call",
        },
        headers=headers,
    )
    assert sched_resp.status_code == 200
    assert sched_resp.json()["success"] is True

    # 2. Action: Mark Contacted
    contact_resp = await async_client.post(
        f"/api/v1/recovery/leads/{lead_id}/actions",
        json={
            "action_type": "mark_contacted",
            "notes": "Spoke to candidate's parent regarding fee payment options",
        },
        headers=headers,
    )
    assert contact_resp.status_code == 200

    # 3. Action: Change Stage to Interested
    stage_resp = await async_client.post(
        f"/api/v1/recovery/leads/{lead_id}/actions",
        json={
            "action_type": "change_stage",
            "new_stage": "Interested",
        },
        headers=headers,
    )
    assert stage_resp.status_code == 200

    # 4. Action: Opt-Out
    opt_resp = await async_client.post(
        f"/api/v1/recovery/leads/{lead_id}/actions",
        json={
            "action_type": "opt_out",
            "notes": "Candidate replied STOP via SMS",
        },
        headers=headers,
    )
    assert opt_resp.status_code == 200
    assert opt_resp.json()["updated_recovery_score"] == 0
    assert opt_resp.json()["updated_recovery_category"] == "HEALTHY PIPELINE"

    # Verify that generating outreach message fails for opted-out lead
    msg_resp = await async_client.post(
        f"/api/v1/recovery/leads/{lead_id}/generate-message",
        json={
            "scenario": "fee_structure",
            "language": "en",
            "channel": "whatsapp",
        },
        headers=headers,
    )
    assert msg_resp.status_code == 400
    assert "opted out" in msg_resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_recovery_ai_message_generation_scenarios_and_languages(
    async_client: AsyncClient, db_session: AsyncSession
):
    tokens = await register_org(async_client, "rec_aimsg@example.com", "AI Message Academy")
    headers = auth_headers(tokens)

    lead_resp = await async_client.post(
        "/api/v1/leads",
        json={
            "first_name": "Ananya",
            "last_name": "Sundaram",
            "phone": "9840666666",
            "course_of_interest": "NEET Intensive",
        },
        headers=headers,
    )
    lead_id = lead_resp.json()["id"]

    # 1. English message: missed_counselling
    msg1 = await async_client.post(
        f"/api/v1/recovery/leads/{lead_id}/generate-message",
        json={
            "scenario": "missed_counselling",
            "language": "en",
            "channel": "whatsapp",
        },
        headers=headers,
    )
    assert msg1.status_code == 201
    d1 = msg1.json()
    assert d1["scenario"] == "missed_counselling"
    assert d1["language"] == "en"
    assert "Ananya" in d1["generated_content"]
    assert "Reply STOP to opt out" in d1["generated_content"]
    assert d1["is_approved"] is False  # Human approval gate

    # 2. Tamil message: fee_structure
    msg2 = await async_client.post(
        f"/api/v1/recovery/leads/{lead_id}/generate-message",
        json={
            "scenario": "fee_structure",
            "language": "ta",
            "channel": "whatsapp",
        },
        headers=headers,
    )
    assert msg2.status_code == 201
    d2 = msg2.json()
    assert d2["language"] == "ta"
    assert "வணக்கம்" in d2["generated_content"]
    assert "STOP" in d2["generated_content"]

    # 3. Bilingual message: initial_enquiry
    msg3 = await async_client.post(
        f"/api/v1/recovery/leads/{lead_id}/generate-message",
        json={
            "scenario": "initial_enquiry",
            "language": "bilingual",
            "channel": "whatsapp",
        },
        headers=headers,
    )
    assert msg3.status_code == 201
    d3 = msg3.json()
    assert "Dear Ananya" in d3["generated_content"]
    assert "வணக்கம்" in d3["generated_content"]


@pytest.mark.asyncio
async def test_recovery_analytics_and_tenant_isolation(async_client: AsyncClient, db_session: AsyncSession):
    tokens_org1 = await register_org(async_client, "rec_org1@example.com", "Org One Academy")
    tokens_org2 = await register_org(async_client, "rec_org2@example.com", "Org Two Academy")

    h1 = auth_headers(tokens_org1)
    h2 = auth_headers(tokens_org2)

    # Lead in Org 1
    lead_res1 = await async_client.post(
        "/api/v1/leads",
        json={
            "first_name": "Org1Student",
            "phone": "9840777777",
            "course_of_interest": "Architecture B.Arch",
        },
        headers=h1,
    )
    lead1_id = lead_res1.json()["id"]

    # Analytics for Org 1
    an_resp1 = await async_client.get("/api/v1/recovery/analytics", headers=h1)
    assert an_resp1.status_code == 200
    an1 = an_resp1.json()
    assert "category_distribution" in an1
    assert "course_recovery_stats" in an1
    assert len(an1["category_distribution"]) == 7

    # Org 2 attempting to access Org 1's lead recovery dossier -> 404 / access denied
    cross_resp = await async_client.get(f"/api/v1/recovery/leads/{lead1_id}", headers=h2)
    assert cross_resp.status_code == 404

    # Org 2 attempting to execute action on Org 1's lead -> 400 or 404
    cross_act = await async_client.post(
        f"/api/v1/recovery/leads/{lead1_id}/actions",
        json={
            "action_type": "mark_contacted",
            "notes": "Hacker contact",
        },
        headers=h2,
    )
    assert cross_act.status_code in [400, 404]

    # Org 2 attempting to generate message for Org 1's lead -> 400 or 404
    cross_gen = await async_client.post(
        f"/api/v1/recovery/leads/{lead1_id}/generate-message",
        json={
            "scenario": "initial_enquiry",
            "language": "en",
            "channel": "whatsapp",
        },
        headers=h2,
    )
    assert cross_gen.status_code in [400, 404]
