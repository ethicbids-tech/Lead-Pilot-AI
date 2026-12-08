from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.activity import Activity
from app.models.followup_task import FollowupTask
from app.models.lead import Lead
from app.services.recovery_scoring_service import (
    DEFAULT_CONFIG,
    RecoveryScoringConfig,
    RecoveryScoringService,
)


def make_lead(
    org_id: uuid.UUID,
    first_name: str = "TestStudent",
    status: str = "New Enquiry",
    created_at: datetime | None = None,
    last_contacted_at: datetime | None = None,
    is_opted_out: bool = False,
    notes: str | None = None,
    custom_fields: dict | None = None,
) -> Lead:
    now = datetime.now(timezone.utc)
    return Lead(
        id=uuid.uuid4(),
        organisation_id=org_id,
        first_name=first_name,
        last_name="Kumar",
        email=f"{first_name.lower()}@example.com",
        phone="9840111222",
        course_of_interest="NEET MBBS Intensive",
        source="Website",
        status=status,
        is_active=True,
        is_opted_out=is_opted_out,
        notes=notes,
        custom_fields=custom_fields,
        created_at=created_at or now,
        last_contacted_at=last_contacted_at,
    )


def test_recovery_score_positive_factors():
    org_id = uuid.uuid4()
    now = datetime.now(timezone.utc)
    lead = make_lead(org_id=org_id, status="Application Started", last_contacted_at=now - timedelta(days=2))

    # Add activities
    acts = [
        Activity(
            id=uuid.uuid4(),
            organisation_id=org_id,
            lead_id=lead.id,
            activity_type="counselling_completed",
            title="Attended in-person counselling",
            created_at=now - timedelta(days=5),
        ),
        Activity(
            id=uuid.uuid4(),
            organisation_id=org_id,
            lead_id=lead.id,
            activity_type="call_completed",
            title="Phone discussion on syllabus",
            created_at=now - timedelta(days=2),
        ),
        Activity(
            id=uuid.uuid4(),
            organisation_id=org_id,
            lead_id=lead.id,
            activity_type="message_sent",
            title="Sent brochure",
            created_at=now - timedelta(days=6),
        ),
    ]

    detail = RecoveryScoringService.evaluate_lead(lead, activities=acts, tasks=[])
    # Expected: Base (20) + Recent Response (15) + Counselling Attended (20) + App Started (15) + High Engagement (10) = 80
    assert detail.recovery_score >= 80
    assert detail.recovery_category == "HIGH PRIORITY"
    assert detail.is_eligible_for_outreach is True
    factor_names = [f.name for f in detail.factors]
    assert "Admission Enquiry Inception" in factor_names
    assert "Recent Engagement / Response" in factor_names
    assert "Counselling Attended" in factor_names
    assert "Application Process Underway" in factor_names


def test_recovery_score_negative_adjustments():
    org_id = uuid.uuid4()
    now = datetime.now(timezone.utc)
    # Lead created 30 days ago, no contact for 30 days
    lead = make_lead(
        org_id=org_id,
        status="Contacted",
        created_at=now - timedelta(days=30),
        last_contacted_at=now - timedelta(days=30),
    )

    # 3 unanswered call attempts
    acts = [
        Activity(
            id=uuid.uuid4(),
            organisation_id=org_id,
            lead_id=lead.id,
            activity_type="call_unanswered",
            title="Call not answered",
            created_at=now - timedelta(days=15),
        ),
        Activity(
            id=uuid.uuid4(),
            organisation_id=org_id,
            lead_id=lead.id,
            activity_type="call_unanswered",
            title="Call not answered",
            created_at=now - timedelta(days=10),
        ),
        Activity(
            id=uuid.uuid4(),
            organisation_id=org_id,
            lead_id=lead.id,
            activity_type="call_unanswered",
            title="Call not answered",
            created_at=now - timedelta(days=5),
        ),
    ]

    detail = RecoveryScoringService.evaluate_lead(lead, activities=acts, tasks=[])
    # Base 20 - 10 (unresponsive) - 25 (severe inactivity >= 28 days) = -15 -> clamped to 0
    assert detail.recovery_score == 0
    factor_names = [f.name for f in detail.factors]
    assert "Unresponsive Attempts" in factor_names
    assert "Severe Inactivity Decay" in factor_names


def test_opt_out_strictly_enforced():
    org_id = uuid.uuid4()
    lead = make_lead(org_id=org_id, is_opted_out=True, status="Contacted")

    detail = RecoveryScoringService.evaluate_lead(lead, activities=[], tasks=[])
    assert detail.recovery_score == 0
    assert detail.is_eligible_for_outreach is False
    assert detail.recovery_category == "HEALTHY PIPELINE"
    assert "opt out" in detail.explanation.lower()
    assert "do not contact" in detail.recommended_action.lower()


def test_classification_urgent_recovery():
    org_id = uuid.uuid4()
    now = datetime.now(timezone.utc)
    lead = make_lead(org_id=org_id, status="Contacted", last_contacted_at=now - timedelta(days=5))

    # Overdue task past 48 hours
    tasks = [
        FollowupTask(
            id=uuid.uuid4(),
            organisation_id=org_id,
            lead_id=lead.id,
            title="Closing call",
            scheduled_at=now - timedelta(hours=50),
            status="Pending",
            is_escalated=True,
            reschedule_count=2,
        )
    ]

    detail = RecoveryScoringService.evaluate_lead(lead, activities=[], tasks=tasks)
    assert detail.recovery_category == "URGENT RECOVERY"
    assert "Immediate action required" in detail.explanation


def test_classification_counselling_recovery():
    org_id = uuid.uuid4()
    now = datetime.now(timezone.utc)
    # Lead in Counselling Scheduled, but last update was 3 days ago (appointment elapsed)
    lead = make_lead(
        org_id=org_id,
        status="Counselling Scheduled",
        created_at=now - timedelta(days=5),
        last_contacted_at=now - timedelta(days=3),
    )

    detail = RecoveryScoringService.evaluate_lead(lead, activities=[], tasks=[])
    assert detail.recovery_category == "COUNSELLING RECOVERY"
    assert "Counselling session was scheduled" in detail.explanation


def test_classification_application_recovery():
    org_id = uuid.uuid4()
    now = datetime.now(timezone.utc)
    # Lead in Application Started for 4 days without contact
    lead = make_lead(
        org_id=org_id,
        status="Application Started",
        created_at=now - timedelta(days=6),
        last_contacted_at=now - timedelta(days=4),
    )

    detail = RecoveryScoringService.evaluate_lead(lead, activities=[], tasks=[])
    assert detail.recovery_category == "APPLICATION RECOVERY"
    assert "Application was started" in detail.explanation


def test_classification_followup_due():
    org_id = uuid.uuid4()
    now = datetime.now(timezone.utc)
    lead = make_lead(org_id=org_id, status="Contacted", last_contacted_at=now - timedelta(days=2))

    # Overdue task by 10 hours (< 48h)
    tasks = [
        FollowupTask(
            id=uuid.uuid4(),
            organisation_id=org_id,
            lead_id=lead.id,
            title="Follow-up call",
            scheduled_at=now - timedelta(hours=10),
            status="Pending",
        )
    ]

    detail = RecoveryScoringService.evaluate_lead(lead, activities=[], tasks=tasks)
    assert detail.recovery_category == "FOLLOW-UP DUE"


def test_classification_re_engagement():
    org_id = uuid.uuid4()
    now = datetime.now(timezone.utc)
    # Lead in Interested stage, no contact for 9 days
    lead = make_lead(
        org_id=org_id,
        status="Interested",
        created_at=now - timedelta(days=12),
        last_contacted_at=now - timedelta(days=9),
    )

    detail = RecoveryScoringService.evaluate_lead(lead, activities=[], tasks=[])
    assert detail.recovery_category == "RE-ENGAGEMENT"


def test_classification_healthy_pipeline_confirmed():
    org_id = uuid.uuid4()
    lead = make_lead(org_id=org_id, status="Admission Confirmed")

    detail = RecoveryScoringService.evaluate_lead(lead, activities=[], tasks=[])
    assert detail.recovery_category == "HEALTHY PIPELINE"
    assert detail.is_eligible_for_outreach is False


@pytest.mark.asyncio
async def test_recalculate_and_persist_database(db_session: AsyncSession):
    org_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    # 1. Create lead in database
    lead = make_lead(
        org_id=org_id,
        first_name="PersistStudent",
        status="Interested",
        created_at=now - timedelta(days=10),
        last_contacted_at=now - timedelta(days=8),
    )
    db_session.add(lead)
    await db_session.commit()
    await db_session.refresh(lead)

    # Verify initial state
    assert lead.recovery_score == 0
    assert lead.recovery_category is None

    # 2. Recalculate and persist
    res = await RecoveryScoringService.recalculate_and_persist(db=db_session, lead=lead)
    assert res.recovery_score > 0
    assert res.recovery_category == "RE-ENGAGEMENT"

    # 3. Reload from DB to verify persisted fields
    refreshed_lead = await db_session.get(Lead, lead.id)
    assert refreshed_lead is not None
    assert refreshed_lead.recovery_score == res.recovery_score
    assert refreshed_lead.recovery_category == "RE-ENGAGEMENT"
