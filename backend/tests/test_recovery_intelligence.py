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
from app.services.lead_scoring_service import LeadScoringService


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
async def test_lead_scoring_rules_and_explainability(async_client: AsyncClient, db_session: AsyncSession):
    tokens = await register_org(async_client, "score_test@example.com", "Score Test Academy")
    headers = auth_headers(tokens)

    # 1. Create a lead with high-intent course (MBBS) and email
    lead_res = await async_client.post(
        "/api/v1/leads",
        json={
            "first_name": "Priya",
            "last_name": "Raman",
            "email": "priya.raman@example.com",
            "phone": "9840123456",
            "course_of_interest": "NEET MBBS Coaching",
        },
        headers=headers,
    )
    assert lead_res.status_code == 201
    lead_id = lead_res.json()["id"]

    # 2. Query score explanation
    explain_res = await async_client.get(
        f"/api/v1/recovery/scores/{lead_id}/explain",
        headers=headers,
    )
    assert explain_res.status_code == 200
    data = explain_res.json()

    assert data["lead_id"] == lead_id
    assert data["lead_name"] == "Priya Raman"
    # Factors checked: Baseline (10) + Email (5) + Course (10) + High-intent (15) = 40 (Warm)
    assert data["score"] >= 40
    factor_names = [f["name"] for f in data["factors"]]
    assert "Baseline Enquiry" in factor_names
    assert "Email Provided" in factor_names
    assert "Target Course Declared" in factor_names
    assert "High-Intent Course Category" in factor_names
    assert len(data["recommended_action"]) > 0

    # 3. Add an activity for call connected and recalculate
    act_res = await async_client.post(
        f"/api/v1/leads/{lead_id}/activities",
        json={
            "activity_type": "call_completed",
            "title": "Initial counseling call answered",
            "description": "Student confirmed interest in weekend NEET batch",
        },
        headers=headers,
    )
    assert act_res.status_code == 201

    recalc_res = await async_client.post(
        f"/api/v1/recovery/scores/{lead_id}/recalculate",
        headers=headers,
    )
    assert recalc_res.status_code == 200
    recalc_data = recalc_res.json()
    assert recalc_data["score"] >= 65  # gained +25 for active call response
    assert any("Active Engagement" in f["name"] for f in recalc_data["factors"])


@pytest.mark.asyncio
async def test_detect_missed_leads_past_24h(async_client: AsyncClient, db_session: AsyncSession):
    tokens = await register_org(async_client, "missed_test@example.com", "Missed Institute")
    headers = auth_headers(tokens)

    # Create lead
    lead_res = await async_client.post(
        "/api/v1/leads",
        json={
            "first_name": "Arun",
            "phone": "9840999901",
            "course_of_interest": "JEE Advanced",
        },
        headers=headers,
    )
    assert lead_res.status_code == 201
    lead_id = uuid.UUID(lead_res.json()["id"])

    # Simulate lead created 30 hours ago with zero contact
    lead_db = await db_session.get(Lead, lead_id)
    assert lead_db is not None
    lead_db.created_at = datetime.now(timezone.utc) - timedelta(hours=30)
    lead_db.last_contacted_at = None
    await db_session.commit()

    # Query missed leads (hours=24)
    missed_res = await async_client.get(
        "/api/v1/recovery/missed-leads?hours=24",
        headers=headers,
    )
    assert missed_res.status_code == 200
    missed_list = missed_res.json()
    assert any(m["lead_id"] == str(lead_id) for m in missed_list)
    item = next(m for m in missed_list if m["lead_id"] == str(lead_id))
    assert item["hours_uncontacted"] >= 29


@pytest.mark.asyncio
async def test_detect_stalled_leads(async_client: AsyncClient, db_session: AsyncSession):
    tokens = await register_org(async_client, "stalled_test@example.com", "Stalled Academy")
    headers = auth_headers(tokens)

    lead_res = await async_client.post(
        "/api/v1/leads",
        json={
            "first_name": "Kavitha",
            "phone": "9840999902",
            "course_of_interest": "Data Science",
        },
        headers=headers,
    )
    assert lead_res.status_code == 201
    lead_id = uuid.UUID(lead_res.json()["id"])

    # Move to Interested stage
    await async_client.post(
        "/api/v1/pipeline/transition",
        json={"lead_id": str(lead_id), "to_stage": "Interested"},
        headers=headers,
    )

    # Backdate contact to 10 days ago
    lead_db = await db_session.get(Lead, lead_id)
    assert lead_db is not None
    ten_days_ago = datetime.now(timezone.utc) - timedelta(days=10)
    lead_db.last_contacted_at = ten_days_ago
    lead_db.updated_at = ten_days_ago
    await db_session.commit()

    # Query stalled leads (days=7)
    stalled_res = await async_client.get(
        "/api/v1/recovery/stalled-leads?days=7",
        headers=headers,
    )
    assert stalled_res.status_code == 200
    stalled_list = stalled_res.json()
    assert any(s["lead_id"] == str(lead_id) for s in stalled_list)
    item = next(s for s in stalled_list if s["lead_id"] == str(lead_id))
    assert item["days_inactive"] >= 9


@pytest.mark.asyncio
async def test_detect_overdue_tasks(async_client: AsyncClient, db_session: AsyncSession):
    tokens = await register_org(async_client, "overdue_rec@example.com", "Overdue Institute")
    headers = auth_headers(tokens)

    lead_res = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "Suresh", "phone": "9840999903"},
        headers=headers,
    )
    lead_id = lead_res.json()["id"]

    # Create task scheduled 36 hours ago
    past_time = (datetime.now(timezone.utc) - timedelta(hours=36)).isoformat()
    task_res = await async_client.post(
        "/api/v1/followups",
        json={
            "lead_id": lead_id,
            "title": "Fee discussion call",
            "scheduled_at": past_time,
            "priority": "High",
        },
        headers=headers,
    )
    assert task_res.status_code == 201
    task_id = task_res.json()["id"]

    # Query overdue tasks in recovery
    overdue_res = await async_client.get(
        "/api/v1/recovery/overdue-tasks",
        headers=headers,
    )
    assert overdue_res.status_code == 200
    tasks = overdue_res.json()
    assert any(t["task_id"] == task_id for t in tasks)
    item = next(t for t in tasks if t["task_id"] == task_id)
    assert item["hours_overdue"] >= 35
    assert item["severity"] in ["urgent", "critical"]


@pytest.mark.asyncio
async def test_recovery_summary(async_client: AsyncClient, db_session: AsyncSession):
    tokens = await register_org(async_client, "summary_rec@example.com", "Summary Academy")
    headers = auth_headers(tokens)

    # Create one normal lead and one backdated missed lead
    l1 = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "ActiveLead", "phone": "9840999911"},
        headers=headers,
    )
    l2 = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "MissedLead", "phone": "9840999912"},
        headers=headers,
    )
    l2_id = uuid.UUID(l2.json()["id"])
    lead_db = await db_session.get(Lead, l2_id)
    lead_db.created_at = datetime.now(timezone.utc) - timedelta(hours=30)
    lead_db.last_contacted_at = None
    await db_session.commit()

    summary_res = await async_client.get(
        "/api/v1/recovery/summary",
        headers=headers,
    )
    assert summary_res.status_code == 200
    data = summary_res.json()
    assert data["missed_leads_count"] >= 1
    assert data["total_at_risk"] >= 1
    assert 0 <= data["recovery_health_score"] <= 100


@pytest.mark.asyncio
async def test_generate_recovery_tasks_and_bilingual_messages(async_client: AsyncClient, db_session: AsyncSession):
    tokens = await register_org(async_client, "actions_rec@example.com", "Action Academy")
    headers = auth_headers(tokens)

    lead_res = await async_client.post(
        "/api/v1/leads",
        json={
            "first_name": "Meena",
            "last_name": "Sundaram",
            "phone": "9840999920",
            "course_of_interest": "Civil Services Foundation",
        },
        headers=headers,
    )
    lead_id = lead_res.json()["id"]

    # Trigger recovery task generation
    gen_res = await async_client.post(
        "/api/v1/recovery/generate-tasks",
        json={"lead_ids": [lead_id], "category": "missed"},
        headers=headers,
    )
    assert gen_res.status_code == 200
    data = gen_res.json()
    assert data["tasks_created"] == 1
    assert len(data["recovery_task_ids"]) == 1
    assert len(data["suggested_messages"]) == 2  # en and ta

    languages = [m["language"] for m in data["suggested_messages"]]
    assert "en" in languages
    assert "ta" in languages

    # Verify English contains opt-out compliance
    en_msg = next(m for m in data["suggested_messages"] if m["language"] == "en")
    assert "STOP" in en_msg["suggested_text"]
    assert "Meena" in en_msg["suggested_text"]

    # Verify Tamil contains opt-out compliance
    ta_msg = next(m for m in data["suggested_messages"] if m["language"] == "ta")
    assert "STOP" in ta_msg["suggested_text"]
    assert "வணக்கம்" in ta_msg["suggested_text"]

    # Verify lead recovery_status was updated
    lead_check = await async_client.get(f"/api/v1/leads/{lead_id}", headers=headers)
    assert lead_check.json()["recovery_status"] == "recovery_scheduled"


@pytest.mark.asyncio
async def test_recovery_tenant_isolation(async_client: AsyncClient):
    tokens_a = await register_org(async_client, "org_a_rec@example.com", "Org A Rec")
    tokens_b = await register_org(async_client, "org_b_rec@example.com", "Org B Rec")

    headers_a = auth_headers(tokens_a)
    headers_b = auth_headers(tokens_b)

    # Org A creates a lead
    lead_res = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "OrgALead", "phone": "9840999933"},
        headers=headers_a,
    )
    lead_a_id = lead_res.json()["id"]

    # Org B attempts to explain score for Org A lead -> 404
    explain_res = await async_client.get(
        f"/api/v1/recovery/scores/{lead_a_id}/explain",
        headers=headers_b,
    )
    assert explain_res.status_code == 404

    # Org B attempts to recalculate score for Org A lead -> 404
    recalc_res = await async_client.post(
        f"/api/v1/recovery/scores/{lead_a_id}/recalculate",
        headers=headers_b,
    )
    assert recalc_res.status_code == 404
