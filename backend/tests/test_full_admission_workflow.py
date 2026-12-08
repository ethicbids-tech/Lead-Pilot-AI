from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
import pytest
from httpx import AsyncClient


def auth_headers(tokens: dict) -> dict:
    return {"Authorization": f"Bearer {tokens['access_token']}"}


@pytest.mark.asyncio
async def test_full_23_step_admission_recovery_workflow(async_client: AsyncClient):
    """
    Executes the complete 23-step admissions recovery intelligence lifecycle:
    From initial inquiry through follow-up, overdue recovery, multilingual AI message
    generation, human counselor review, stage transitions, analytics updates,
    admission confirmation, and regulatory opt-out compliance.
    """

    # -------------------------------------------------------------------------
    # Setup: Register Organisation (Apex Institute of Technology) & Counsellor
    # -------------------------------------------------------------------------
    director_res = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "director_apex@example.com",
            "password": "SecurePassword123!",
            "full_name": "Dr. Rajeshwar (Director)",
            "organisation_name": "Apex Institute of Technology",
        },
    )
    assert director_res.status_code == 201, director_res.text
    director_tokens = director_res.json()
    director_headers = auth_headers(director_tokens)

    # Fetch organization details
    org_res = await async_client.get("/api/v1/organisations/me", headers=director_headers)
    assert org_res.status_code == 200
    org_id = org_res.json()[0]["id"]

    # Invite a counsellor
    invite_res = await async_client.post(
        f"/api/v1/organisations/{org_id}/invite",
        json={"email": "counsellor_kiran@example.com", "role": "counsellor"},
        headers=director_headers,
    )
    assert invite_res.status_code == 201
    invite_token = invite_res.json()["token"]

    # Register counsellor user & accept invite
    counsellor_reg = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "counsellor_kiran@example.com",
            "password": "CounsellorPass123!",
            "full_name": "Kiran Kumar (Senior Counsellor)",
            "organisation_name": "Temporary Org",
        },
    )
    assert counsellor_reg.status_code == 201
    counsellor_tokens = counsellor_reg.json()
    counsellor_headers = auth_headers(counsellor_tokens)

    accept_res = await async_client.post(
        f"/api/v1/organisations/{org_id}/accept-invite",
        json={"token": invite_token},
        headers=counsellor_headers,
    )
    assert accept_res.status_code == 200
    counsellor_me = await async_client.get("/api/v1/auth/me", headers=counsellor_headers)
    counsellor_id = counsellor_me.json()["id"]

    # =========================================================================
    # STEP 1: Create a lead
    # =========================================================================
    create_lead_res = await async_client.post(
        "/api/v1/leads",
        json={
            "first_name": "Kavitha",
            "last_name": "Sundaram",
            "email": "kavitha.s@example.com",
            "phone": "+919876543210",
            "course_of_interest": "B.Tech Computer Science (AI & ML)",
            "source": "Website Portal",
            "priority": "Hot",
            "notes": "Student interested in AI specialization and scholarship info.",
        },
        headers=director_headers,
    )
    assert create_lead_res.status_code == 201, create_lead_res.text
    lead = create_lead_res.json()
    lead_id = lead["id"]
    assert lead["first_name"] == "Kavitha"
    assert lead["status"] == "New Enquiry"

    # =========================================================================
    # STEP 2: Verify the lead appears in the lead workspace
    # =========================================================================
    list_leads_res = await async_client.get(
        "/api/v1/leads",
        params={"search": "Kavitha"},
        headers=director_headers,
    )
    assert list_leads_res.status_code == 200
    lead_workspace = list_leads_res.json()
    assert lead_workspace["total"] >= 1
    assert any(item["id"] == lead_id for item in lead_workspace["items"])

    # =========================================================================
    # STEP 3: Assign a counsellor
    # =========================================================================
    assign_res = await async_client.post(
        f"/api/v1/leads/{lead_id}/assign",
        json={"assigned_to_id": counsellor_id},
        headers=director_headers,
    )
    assert assign_res.status_code == 200
    assert assign_res.json()["assigned_to_id"] == counsellor_id

    # =========================================================================
    # STEP 4: Move the lead through the admissions pipeline
    # =========================================================================
    transition_res = await async_client.post(
        "/api/v1/pipeline/transition",
        json={
            "lead_id": lead_id,
            "to_stage": "Contacted",
            "notes": "Introductory contact initiated by Kiran.",
        },
        headers=director_headers,
    )
    assert transition_res.status_code == 200
    assert transition_res.json()["status"] == "Contacted"

    # =========================================================================
    # STEP 5: Schedule a follow-up
    # =========================================================================
    tomorrow = datetime.now(timezone.utc) + timedelta(days=1)
    task_res = await async_client.post(
        "/api/v1/followups",
        json={
            "lead_id": lead_id,
            "title": "Academic Syllabus Consultation",
            "task_type": "Phone Call",
            "scheduled_at": tomorrow.isoformat(),
            "priority": "High",
            "assigned_to_id": counsellor_id,
        },
        headers=director_headers,
    )
    assert task_res.status_code == 201
    task_id = task_res.json()["id"]

    # =========================================================================
    # STEP 6: Record a contact attempt
    # =========================================================================
    activity_res = await async_client.post(
        f"/api/v1/leads/{lead_id}/activities",
        json={
            "activity_type": "call_attempted",
            "title": "Initial counseling call attempt",
            "description": "Student was attending lecture, requested callback in evening.",
        },
        headers=director_headers,
    )
    assert activity_res.status_code == 201

    # =========================================================================
    # STEP 7: Verify the activity timeline
    # =========================================================================
    timeline_res = await async_client.get(
        f"/api/v1/leads/{lead_id}/activities",
        headers=director_headers,
    )
    assert timeline_res.status_code == 200
    activities = timeline_res.json()
    activity_types = [a["activity_type"] for a in activities]
    assert "lead_created" in activity_types
    assert "stage_transition" in activity_types
    assert "call_attempted" in activity_types

    # =========================================================================
    # STEP 8: Make the follow-up overdue
    # =========================================================================
    yesterday = datetime.now(timezone.utc) - timedelta(days=2)
    reschedule_res = await async_client.post(
        f"/api/v1/followups/{task_id}/reschedule",
        json={
            "new_scheduled_at": yesterday.isoformat(),
            "reason": "Simulating overdue SLA window for recovery testing",
        },
        headers=director_headers,
    )
    assert reschedule_res.status_code == 200

    # Run overdue check sweep
    sweep_res = await async_client.post(
        "/api/v1/followups/run-overdue-check",
        headers=director_headers,
    )
    assert sweep_res.status_code == 200

    # =========================================================================
    # STEP 9: Verify that the lead appears in the recovery queue
    # =========================================================================
    rec_queue_res = await async_client.get(
        "/api/v1/recovery/queue",
        params={"search": "Kavitha"},
        headers=director_headers,
    )
    assert rec_queue_res.status_code == 200
    queue_data = rec_queue_res.json()
    assert queue_data["total"] >= 1
    queue_item = next((item for item in queue_data["items"] if str(item["lead_id"]) == str(lead_id)), None)
    assert queue_item is not None

    # =========================================================================
    # STEP 10: Verify the recovery category
    # =========================================================================
    assert queue_item["recovery_category"] in ("FOLLOW-UP DUE", "URGENT RECOVERY")

    # =========================================================================
    # STEP 11: Verify the recovery score and score explanation
    # =========================================================================
    assert 0 <= queue_item["recovery_score"] <= 100

    # 11a. Phase 1 Lead Scoring explainability
    explain_res = await async_client.get(
        f"/api/v1/recovery/scores/{lead_id}/explain",
        headers=director_headers,
    )
    assert explain_res.status_code == 200
    explanation = explain_res.json()
    assert "factors" in explanation
    assert len(explanation["factors"]) > 0

    # 11b. Phase 2 Recovery Intelligence Dossier & factors
    dossier_res = await async_client.get(
        f"/api/v1/recovery/leads/{lead_id}",
        headers=director_headers,
    )
    assert dossier_res.status_code == 200
    dossier = dossier_res.json()
    assert dossier["score_detail"]["recovery_score"] == queue_item["recovery_score"]
    assert len(dossier["score_detail"]["factors"]) > 0
    assert "explanation" in dossier["score_detail"]

    # =========================================================================
    # STEP 12: Generate an English message
    # =========================================================================
    gen_en = await async_client.post(
        f"/api/v1/recovery/leads/{lead_id}/generate-message",
        json={
            "scenario": "course_info",
            "language": "en",
            "channel": "whatsapp",
        },
        headers=director_headers,
    )
    assert gen_en.status_code in (200, 201)
    msg_en_data = gen_en.json()
    msg_id = msg_en_data["id"]
    assert "Kavitha" in msg_en_data["generated_content"]
    assert "STOP" in msg_en_data["generated_content"]
    assert msg_en_data["language"] == "en"

    # =========================================================================
    # STEP 13: Generate a Tamil message
    # =========================================================================
    gen_ta = await async_client.post(
        f"/api/v1/recovery/leads/{lead_id}/generate-message",
        json={
            "scenario": "fee_structure",
            "language": "ta",
            "channel": "whatsapp",
        },
        headers=director_headers,
    )
    assert gen_ta.status_code in (200, 201)
    msg_ta_data = gen_ta.json()
    assert "STOP" in msg_ta_data["generated_content"]
    assert msg_ta_data["language"] == "ta"

    # =========================================================================
    # STEP 14: Generate a bilingual message
    # =========================================================================
    gen_bi = await async_client.post(
        f"/api/v1/recovery/leads/{lead_id}/generate-message",
        json={
            "scenario": "counselling_invitation",
            "language": "bilingual",
            "channel": "whatsapp",
        },
        headers=director_headers,
    )
    assert gen_bi.status_code in (200, 201)
    msg_bi_data = gen_bi.json()
    assert "---" in msg_bi_data["generated_content"]
    assert "STOP" in msg_bi_data["generated_content"]

    # =========================================================================
    # STEP 15: Edit the message & Approve (Human Counselor in the Loop)
    # =========================================================================
    edited_text = (
        "Dear Kavitha, our Admissions Dean would like to personally offer you a campus visit slot "
        "this Saturday at 11 AM. Reply STOP to opt out."
    )
    edit_res = await async_client.patch(
        f"/api/v1/ai/messages/{msg_id}",
        json={"edited_content": edited_text},
        headers=director_headers,
    )
    assert edit_res.status_code == 200
    assert edit_res.json()["edited_content"] == edited_text

    approve_res = await async_client.post(
        f"/api/v1/ai/messages/{msg_id}/approve",
        headers=director_headers,
    )
    assert approve_res.status_code == 200
    assert approve_res.json()["is_approved"] is True

    # =========================================================================
    # STEP 16: Record that the counsellor contacted the student
    # =========================================================================
    contact_action = await async_client.post(
        f"/api/v1/recovery/leads/{lead_id}/actions",
        json={
            "action_type": "mark_contacted",
            "notes": "Spoke with Kavitha and her parent; they are proceeding to application.",
        },
        headers=director_headers,
    )
    assert contact_action.status_code == 200

    # =========================================================================
    # STEP 17: Verify that the recovery queue updates
    # =========================================================================
    overview_res = await async_client.get("/api/v1/recovery/overview", headers=director_headers)
    assert overview_res.status_code == 200
    assert "total_at_risk" in overview_res.json()

    # =========================================================================
    # STEP 18: Change the pipeline stage
    # =========================================================================
    stage_res = await async_client.post(
        "/api/v1/pipeline/transition",
        json={
            "lead_id": lead_id,
            "to_stage": "Application Started",
            "notes": "Candidate started application online.",
        },
        headers=director_headers,
    )
    assert stage_res.status_code == 200
    assert stage_res.json()["status"] == "Application Started"

    # =========================================================================
    # STEP 19: Verify reporting metrics
    # =========================================================================
    funnel_res = await async_client.get("/api/v1/reports/funnel", headers=director_headers)
    assert funnel_res.status_code == 200
    stages = [s["stage"] for s in funnel_res.json()["stages"]]
    assert "Application Started" in stages

    # =========================================================================
    # STEP 20: Confirm admission
    # =========================================================================
    admit_res = await async_client.post(
        "/api/v1/pipeline/transition",
        json={
            "lead_id": lead_id,
            "to_stage": "Admission Confirmed",
            "notes": "Fee deposited. Seat booked for B.Tech CSE (AI & ML).",
        },
        headers=director_headers,
    )
    assert admit_res.status_code == 200
    assert admit_res.json()["status"] == "Admission Confirmed"

    # =========================================================================
    # STEP 21: Verify the admission is reflected in analytics
    # =========================================================================
    exec_res = await async_client.get("/api/v1/reports/executive", headers=director_headers)
    assert exec_res.status_code == 200
    report = exec_res.json()
    assert report["funnel"]["total_admissions"] >= 1

    # =========================================================================
    # STEP 22: Opt the lead out of communications
    # =========================================================================
    opt_out_res = await async_client.post(
        f"/api/v1/recovery/leads/{lead_id}/actions",
        json={
            "action_type": "opt_out",
            "notes": "Student requested no further marketing communications after admission.",
        },
        headers=director_headers,
    )
    assert opt_out_res.status_code == 200
    assert opt_out_res.json()["success"] is True
    assert opt_out_res.json()["updated_recovery_score"] == 0

    # =========================================================================
    # STEP 23: Verify that message generation and outreach are blocked
    # =========================================================================
    # 23a. AI generate endpoint blocked
    blocked_ai = await async_client.post(
        "/api/v1/ai/generate",
        json={
            "lead_id": lead_id,
            "language": "en",
            "channel": "whatsapp",
            "objective": "followup",
        },
        headers=director_headers,
    )
    assert blocked_ai.status_code == 422
    assert "opted out" in blocked_ai.json()["detail"].lower()

    # 23b. Recovery message generation blocked
    blocked_rec = await async_client.post(
        f"/api/v1/recovery/leads/{lead_id}/generate-message",
        json={"scenario": "course_info", "language": "en", "channel": "whatsapp"},
        headers=director_headers,
    )
    assert blocked_rec.status_code in (400, 422)
    assert "opted out" in blocked_rec.json()["detail"].lower()

    # 23c. Recovery score clamped to 0 and recommendation blocked
    dossier = await async_client.get(f"/api/v1/recovery/leads/{lead_id}", headers=director_headers)
    assert dossier.status_code == 200
    assert dossier.json()["is_opted_out"] is True
    assert dossier.json()["score_detail"]["recovery_score"] == 0
    assert "Do not contact" in dossier.json()["score_detail"]["recommended_action"]
