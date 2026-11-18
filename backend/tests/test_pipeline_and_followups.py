from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
import pytest
from httpx import AsyncClient


async def register_org(client: AsyncClient, email: str, org_name: str) -> dict:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "securepassword123",
            "full_name": "Test Director",
            "organisation_name": org_name,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def auth_headers(tokens: dict) -> dict:
    return {"Authorization": f"Bearer {tokens['access_token']}"}


@pytest.mark.asyncio
async def test_pipeline_stage_transition_success(async_client: AsyncClient):
    tokens = await register_org(async_client, "pipe_owner@example.com", "Pipeline Academy")
    headers = auth_headers(tokens)

    # 1. Create lead (defaults to "New Enquiry")
    lead_res = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "Deepa", "phone": "9876511111", "course_of_interest": "GATE"},
        headers=headers,
    )
    assert lead_res.status_code == 201
    lead_id = lead_res.json()["id"]

    # 2. Transition to "Contacted"
    trans_res = await async_client.post(
        "/api/v1/pipeline/transition",
        json={"lead_id": lead_id, "to_stage": "Contacted", "notes": "Spoke with student"},
        headers=headers,
    )
    assert trans_res.status_code == 200
    assert trans_res.json()["status"] == "Contacted"

    # 3. Check activity timeline
    act_res = await async_client.get(f"/api/v1/leads/{lead_id}/activities", headers=headers)
    assert act_res.status_code == 200
    acts = act_res.json()
    types = [a["activity_type"] for a in acts]
    assert "stage_transition" in types


@pytest.mark.asyncio
async def test_pipeline_stage_transition_requires_reason_for_lost(async_client: AsyncClient):
    tokens = await register_org(async_client, "lost_owner@example.com", "Victory Institute")
    headers = auth_headers(tokens)

    lead_res = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "Karthik", "phone": "9876522222"},
        headers=headers,
    )
    lead_id = lead_res.json()["id"]

    # Attempt to mark "Lost" without reason -> 422
    resp_fail = await async_client.post(
        "/api/v1/pipeline/transition",
        json={"lead_id": lead_id, "to_stage": "Lost"},
        headers=headers,
    )
    assert resp_fail.status_code == 422
    assert "reason is required" in resp_fail.json()["detail"].lower()

    # Provide reason -> Success
    resp_ok = await async_client.post(
        "/api/v1/pipeline/transition",
        json={"lead_id": lead_id, "to_stage": "Lost", "reason": "Fees out of budget"},
        headers=headers,
    )
    assert resp_ok.status_code == 200
    assert resp_ok.json()["status"] == "Lost"


@pytest.mark.asyncio
async def test_pipeline_board_kanban_grouping(async_client: AsyncClient):
    tokens = await register_org(async_client, "board_owner@example.com", "Board Coaching")
    headers = auth_headers(tokens)

    # Create leads in different stages
    await async_client.post(
        "/api/v1/leads",
        json={"first_name": "Student A", "phone": "9876533331", "status": "New Enquiry"},
        headers=headers,
    )
    await async_client.post(
        "/api/v1/leads",
        json={"first_name": "Student B", "phone": "9876533332", "status": "Interested"},
        headers=headers,
    )

    board_res = await async_client.get("/api/v1/pipeline/board", headers=headers)
    assert board_res.status_code == 200
    data = board_res.json()
    assert data["total_leads"] == 2
    assert len(data["stages"]) == 11  # all 11 stages present

    stages_dict = {s["stage"]: s["count"] for s in data["stages"]}
    assert stages_dict["New Enquiry"] == 1
    assert stages_dict["Interested"] == 1
    assert stages_dict["Admission Confirmed"] == 0


@pytest.mark.asyncio
async def test_create_and_complete_followup_task(async_client: AsyncClient):
    tokens = await register_org(async_client, "task_owner@example.com", "Task Academy")
    headers = auth_headers(tokens)

    # Create lead
    lead_res = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "Vikram", "phone": "9876544444"},
        headers=headers,
    )
    lead_id = lead_res.json()["id"]

    # Schedule follow-up tomorrow
    tomorrow = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    task_res = await async_client.post(
        "/api/v1/followups",
        json={
            "lead_id": lead_id,
            "title": "Call candidate regarding demo class",
            "task_type": "Phone Call",
            "scheduled_at": tomorrow,
            "priority": "High",
        },
        headers=headers,
    )
    assert task_res.status_code == 201, task_res.text
    task = task_res.json()
    assert task["status"] == "Pending"
    assert task["is_overdue"] is False
    task_id = task["id"]

    # Complete task and advance stage to "Counselling Scheduled"
    complete_res = await async_client.post(
        f"/api/v1/followups/{task_id}/complete",
        json={
            "outcome_notes": "Candidate agreed to attend Saturday demo session",
            "new_stage": "Counselling Scheduled",
        },
        headers=headers,
    )
    assert complete_res.status_code == 200
    completed_task = complete_res.json()
    assert completed_task["status"] == "Completed"
    assert completed_task["outcome_notes"] == "Candidate agreed to attend Saturday demo session"

    # Verify lead stage was progressed
    lead_check = await async_client.get(f"/api/v1/leads/{lead_id}", headers=headers)
    assert lead_check.json()["status"] == "Counselling Scheduled"


@pytest.mark.asyncio
async def test_reschedule_task_and_escalation(async_client: AsyncClient):
    tokens = await register_org(async_client, "resched_owner@example.com", "Escalation Institute")
    headers = auth_headers(tokens)

    lead_res = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "Pooja", "phone": "9876555555"},
        headers=headers,
    )
    lead_id = lead_res.json()["id"]

    tomorrow = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    task_res = await async_client.post(
        "/api/v1/followups",
        json={"lead_id": lead_id, "title": "Counselling call", "scheduled_at": tomorrow},
        headers=headers,
    )
    task_id = task_res.json()["id"]

    # First reschedule
    day2 = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    r1 = await async_client.post(
        f"/api/v1/followups/{task_id}/reschedule",
        json={"new_scheduled_at": day2, "reason": "Student requested evening"},
        headers=headers,
    )
    assert r1.status_code == 200
    assert r1.json()["reschedule_count"] == 1
    assert r1.json()["is_escalated"] is False

    # Second reschedule -> should trigger escalation
    day3 = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
    r2 = await async_client.post(
        f"/api/v1/followups/{task_id}/reschedule",
        json={"new_scheduled_at": day3, "reason": "Student phone unreachable"},
        headers=headers,
    )
    assert r2.status_code == 200
    assert r2.json()["reschedule_count"] == 2
    assert r2.json()["is_escalated"] is True
    assert "Rescheduled 2 times" in r2.json()["escalation_reason"]


@pytest.mark.asyncio
async def test_overdue_task_detection_and_sweep(async_client: AsyncClient):
    tokens = await register_org(async_client, "overdue_owner@example.com", "Overdue Academy")
    headers = auth_headers(tokens)

    lead_res = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "Manoj", "phone": "9876566666"},
        headers=headers,
    )
    lead_id = lead_res.json()["id"]

    # Schedule task 48 hours ago
    past_date = (datetime.now(timezone.utc) - timedelta(hours=48)).isoformat()
    task_res = await async_client.post(
        "/api/v1/followups",
        json={"lead_id": lead_id, "title": "Urgent verification call", "scheduled_at": past_date},
        headers=headers,
    )
    task_id = task_res.json()["id"]

    # List tasks with filter_type=overdue
    overdue_list = await async_client.get("/api/v1/followups?filter_type=overdue", headers=headers)
    assert overdue_list.status_code == 200
    tasks = overdue_list.json()
    assert len(tasks) == 1
    assert tasks[0]["id"] == task_id
    assert tasks[0]["is_overdue"] is True

    # Trigger overdue escalation sweep
    sweep_res = await async_client.post("/api/v1/followups/run-overdue-check", headers=headers)
    assert sweep_res.status_code == 200
    assert sweep_res.json()["escalated_count"] >= 1

    # Verify task is now escalated
    task_check = await async_client.get(f"/api/v1/followups/{task_id}", headers=headers)
    assert task_check.json()["is_escalated"] is True
    assert "24 hours" in task_check.json()["escalation_reason"]


@pytest.mark.asyncio
async def test_tenant_isolation_pipeline_and_tasks(async_client: AsyncClient):
    tokens_a = await register_org(async_client, "org_a_tasks@example.com", "Institute A")
    tokens_b = await register_org(async_client, "org_b_tasks@example.com", "Institute B")

    # Org A creates a lead and task
    lead_a = await async_client.post(
        "/api/v1/leads",
        json={"first_name": "Student A", "phone": "9876577771"},
        headers=auth_headers(tokens_a),
    )
    lead_a_id = lead_a.json()["id"]

    tomorrow = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    task_a = await async_client.post(
        "/api/v1/followups",
        json={"lead_id": lead_a_id, "title": "Org A task", "scheduled_at": tomorrow},
        headers=auth_headers(tokens_a),
    )
    task_a_id = task_a.json()["id"]

    # Org B attempts to read Org A's task -> 403 Forbidden
    b_read = await async_client.get(
        f"/api/v1/followups/{task_a_id}",
        headers=auth_headers(tokens_b),
    )
    assert b_read.status_code == 403

    # Org B attempts to complete Org A's task -> 403 Forbidden
    b_comp = await async_client.post(
        f"/api/v1/followups/{task_a_id}/complete",
        json={"outcome_notes": "Hacked"},
        headers=auth_headers(tokens_b),
    )
    assert b_comp.status_code == 403

    # Org B attempts to transition Org A's lead -> 403 Forbidden
    b_trans = await async_client.post(
        "/api/v1/pipeline/transition",
        json={"lead_id": lead_a_id, "to_stage": "Contacted"},
        headers=auth_headers(tokens_b),
    )
    assert b_trans.status_code == 403
