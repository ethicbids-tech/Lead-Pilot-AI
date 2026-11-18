from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.lead import Lead


async def register_org(client: AsyncClient, email: str, org_name: str) -> dict:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "securepassword123",
            "full_name": "Analytics Director",
            "organisation_name": org_name,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def auth_headers(tokens: dict) -> dict:
    return {"Authorization": f"Bearer {tokens['access_token']}"}


@pytest.mark.asyncio
async def test_funnel_metrics(async_client: AsyncClient):
    tokens = await register_org(async_client, "funnel_test@example.com", "Funnel Academy")
    headers = auth_headers(tokens)

    # 1. Create leads across different stages
    l1 = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "Student1", "phone": "9840111001", "course_of_interest": "NEET"},
        headers=headers,
    )
    l2 = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "Student2", "phone": "9840111002", "course_of_interest": "JEE"},
        headers=headers,
    )
    l3 = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "Student3", "phone": "9840111003", "course_of_interest": "MBA"},
        headers=headers,
    )
    l2_id = l2.json()["id"]
    l3_id = l3.json()["id"]

    # Transition l2 to Contacted, and l3 to Admission Confirmed
    await async_client.post(
        "/api/v1/pipeline/transition",
        json={"lead_id": l2_id, "to_stage": "Contacted"},
        headers=headers,
    )
    await async_client.post(
        "/api/v1/pipeline/transition",
        json={"lead_id": l3_id, "to_stage": "Admission Confirmed"},
        headers=headers,
    )

    # 2. Query funnel report
    res = await async_client.get("/api/v1/reports/funnel", headers=headers)
    assert res.status_code == 200
    funnel = res.json()
    assert funnel["total_enquiries"] == 3
    assert funnel["total_admissions"] == 1
    assert funnel["overall_conversion_rate"] == 33.33
    assert len(funnel["stages"]) > 0


@pytest.mark.asyncio
async def test_source_and_course_metrics(async_client: AsyncClient):
    tokens = await register_org(async_client, "source_course@example.com", "Course Academy")
    headers = auth_headers(tokens)

    # Create leads with specific sources and courses
    l1 = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "WebUser", "phone": "9840222001", "source": "Website", "course_of_interest": "Data Science"},
        headers=headers,
    )
    l2 = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "WalkinUser", "phone": "9840222002", "source": "Walk-in", "course_of_interest": "Data Science"},
        headers=headers,
    )
    l2_id = l2.json()["id"]

    # Confirm admission for Walk-in lead
    await async_client.post(
        "/api/v1/pipeline/transition",
        json={"lead_id": l2_id, "to_stage": "Admission Confirmed"},
        headers=headers,
    )

    # Query source metrics
    source_res = await async_client.get("/api/v1/reports/sources", headers=headers)
    assert source_res.status_code == 200
    sources = source_res.json()
    assert any(s["source"] == "Walk-in" and s["admissions_confirmed"] == 1 for s in sources)
    assert any(s["source"] == "Website" and s["admissions_confirmed"] == 0 for s in sources)

    # Query course metrics
    course_res = await async_client.get("/api/v1/reports/courses", headers=headers)
    assert course_res.status_code == 200
    courses = course_res.json()
    assert any(c["course"] == "Data Science" and c["total_enquiries"] == 2 and c["admissions_confirmed"] == 1 for c in courses)


@pytest.mark.asyncio
async def test_counsellor_scorecards(async_client: AsyncClient):
    tokens = await register_org(async_client, "counsellor_score@example.com", "Counsellor Academy")
    headers = auth_headers(tokens)
    user_id = tokens["user"]["id"]

    # Create and assign lead to user
    l1 = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "AssignedLead", "phone": "9840333001", "assigned_to_id": user_id},
        headers=headers,
    )
    l1_id = l1.json()["id"]

    # Convert assigned lead to Admission Confirmed
    await async_client.post(
        "/api/v1/pipeline/transition",
        json={"lead_id": l1_id, "to_stage": "Admission Confirmed"},
        headers=headers,
    )

    # Create and complete a task for this counsellor
    task_res = await async_client.post(
        "/api/v1/followups",
        json={
            "lead_id": l1_id,
            "title": "Welcome call",
            "scheduled_at": datetime.now(timezone.utc).isoformat(),
            "assigned_to_id": user_id,
        },
        headers=headers,
    )
    task_id = task_res.json()["id"]
    await async_client.post(
        f"/api/v1/followups/{task_id}/complete",
        json={"outcome_notes": "Student admitted happily"},
        headers=headers,
    )

    # Query counsellor scorecards
    res = await async_client.get("/api/v1/reports/counsellors", headers=headers)
    assert res.status_code == 200
    cards = res.json()
    assert len(cards) >= 1
    my_card = next(c for c in cards if c["user_id"] == user_id)
    assert my_card["assigned_leads"] == 1
    assert my_card["admissions_confirmed"] == 1
    assert my_card["conversion_rate"] == 100.0
    assert my_card["completed_tasks_count"] == 1
    assert my_card["performance_tier"] == "Top Performer"


@pytest.mark.asyncio
async def test_drop_reasons_metrics(async_client: AsyncClient):
    tokens = await register_org(async_client, "drop_reason@example.com", "Drop Academy")
    headers = auth_headers(tokens)

    # Create 2 leads and drop them with mandatory reasons
    l1 = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "DropLead1", "phone": "9840444001"},
        headers=headers,
    )
    l2 = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "DropLead2", "phone": "9840444002"},
        headers=headers,
    )
    l1_id = l1.json()["id"]
    l2_id = l2.json()["id"]

    await async_client.post(
        "/api/v1/pipeline/transition",
        json={"lead_id": l1_id, "to_stage": "Lost", "reason": "Fee structure too high"},
        headers=headers,
    )
    await async_client.post(
        "/api/v1/pipeline/transition",
        json={"lead_id": l2_id, "to_stage": "Not Interested", "reason": "Chose competitor coaching"},
        headers=headers,
    )

    # Query drop reasons report
    res = await async_client.get("/api/v1/reports/drop-reasons", headers=headers)
    assert res.status_code == 200
    reasons = res.json()
    assert len(reasons) >= 2
    reason_texts = [r["reason"] for r in reasons]
    assert "Fee structure too high" in reason_texts
    assert "Chose competitor coaching" in reason_texts


@pytest.mark.asyncio
async def test_recovery_impact_report(async_client: AsyncClient, db_session: AsyncSession):
    tokens = await register_org(async_client, "rec_impact@example.com", "Impact Academy")
    headers = auth_headers(tokens)

    lead_res = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "RecoveredStudent", "phone": "9840555001"},
        headers=headers,
    )
    lead_id = lead_res.json()["id"]

    # Trigger recovery task generation
    await async_client.post(
        "/api/v1/recovery/generate-tasks",
        json={"lead_ids": [lead_id]},
        headers=headers,
    )

    # Advance recovered lead to Admission Confirmed
    await async_client.post(
        "/api/v1/pipeline/transition",
        json={"lead_id": lead_id, "to_stage": "Admission Confirmed"},
        headers=headers,
    )

    # Query recovery impact
    res = await async_client.get("/api/v1/reports/recovery-impact", headers=headers)
    assert res.status_code == 200
    impact = res.json()
    assert impact["total_at_risk_flagged"] >= 1
    assert impact["recovered_admissions"] >= 1
    assert impact["recovery_conversion_rate"] > 0
    assert impact["estimated_recovered_revenue_inr"] >= 60000


@pytest.mark.asyncio
async def test_executive_report_and_tenant_isolation(async_client: AsyncClient):
    tokens_a = await register_org(async_client, "org_a_rep@example.com", "Org A Rep")
    tokens_b = await register_org(async_client, "org_b_rep@example.com", "Org B Rep")
    headers_a = auth_headers(tokens_a)
    headers_b = auth_headers(tokens_b)

    # Org A creates leads
    await async_client.post(
        "/api/v1/leads",
        json={"first_name": "OrgALead", "phone": "9840666001", "source": "Meta Ads"},
        headers=headers_a,
    )

    # Org A gets executive report
    exec_a = await async_client.get("/api/v1/reports/executive", headers=headers_a)
    assert exec_a.status_code == 200
    data_a = exec_a.json()
    assert data_a["funnel"]["total_enquiries"] == 1
    assert any(s["source"] == "Meta Ads" for s in data_a["sources"])

    # Org B gets executive report (must be isolated with 0 enquiries)
    exec_b = await async_client.get("/api/v1/reports/executive", headers=headers_b)
    assert exec_b.status_code == 200
    data_b = exec_b.json()
    assert data_b["funnel"]["total_enquiries"] == 0
    assert len(data_b["sources"]) == 0
