from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Sequence

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.activity import Activity
from app.models.followup_task import FollowupTask
from app.models.lead import Lead
from app.schemas.recovery import RecoveryScoreDetail, ScoreFactor


@dataclass
class RecoveryScoringConfig:
    # Positive weights
    enquiry_baseline: int = 20
    recent_response: int = 15
    counselling_completed: int = 20
    application_started: int = 15
    approaching_deadline: int = 15
    high_engagement: int = 10
    followup_overdue: int = 10

    # Negative adjustments
    unresponsive_attempts_penalty: int = -10
    moderate_inactivity_penalty: int = -15  # >= 14 days
    severe_inactivity_penalty: int = -25    # >= 28 days
    lack_of_interest_penalty: int = -25

    # Thresholds
    deadline_threshold_days: int = 7
    stalled_threshold_days: int = 7
    uncontacted_sla_hours: int = 24
    critical_overdue_hours: int = 48


DEFAULT_CONFIG = RecoveryScoringConfig()


class RecoveryScoringService:
    @classmethod
    def evaluate_lead(
        cls,
        lead: Lead,
        activities: Sequence[Activity] | None = None,
        tasks: Sequence[FollowupTask] | None = None,
        config: RecoveryScoringConfig = DEFAULT_CONFIG,
        admission_deadline: datetime | None = None,
    ) -> RecoveryScoreDetail:
        """Deterministic, rule-based evaluation of a lead's Recovery Priority Score (0–100) and Category.
        
        NOTE: Scores represent operational urgency for admission recovery intervention
        and do not claim to represent statistically validated conversion probabilities.
        """
        full_name = f"{lead.first_name} {lead.last_name or ''}".strip()
        now = datetime.now(timezone.utc)

        # -------------------------------------------------------------------------
        # 1. OPT-OUT ENFORCEMENT GATE
        # -------------------------------------------------------------------------
        # Explicit opt-outs must NEVER be eligible for outreach under any circumstance.
        if lead.is_opted_out or (lead.notes and "STOP" in lead.notes.upper() and "OPT" in lead.notes.upper()):
            return RecoveryScoreDetail(
                lead_id=lead.id,
                lead_name=full_name,
                recovery_score=0,
                recovery_category="HEALTHY PIPELINE",
                is_eligible_for_outreach=False,
                factors=[
                    ScoreFactor(
                        name="Explicit Opt-Out",
                        points=-100,
                        reason="Candidate has explicitly opted out of communications",
                        impact_type="negative",
                    )
                ],
                explanation="Candidate has requested to opt out of communications. Outreach is strictly prohibited.",
                recommended_action="Do not contact. Respect student communication preference.",
                days_inactive=0,
                unanswered_followups_count=0,
                deadline_proximity_days=None,
            )

        # -------------------------------------------------------------------------
        # 2. DATA EXTRACTION & TEMPORAL AUDIT
        # -------------------------------------------------------------------------
        lead_acts = list(activities) if activities is not None else (list(lead.activities) if hasattr(lead, "activities") and lead.activities else [])
        lead_tasks = list(tasks) if tasks is not None else []

        lead_created = lead.created_at.replace(tzinfo=timezone.utc) if lead.created_at.tzinfo is None else lead.created_at
        last_contact = lead.last_contacted_at
        if last_contact and last_contact.tzinfo is None:
            last_contact = last_contact.replace(tzinfo=timezone.utc)

        ref_time = last_contact or lead_created
        days_inactive = max(0, int((now - ref_time).total_seconds() // 86400))
        hours_since_creation = max(0, int((now - lead_created).total_seconds() // 3600))

        # Check pending tasks and overdue status
        pending_tasks = [t for t in lead_tasks if t.status == "Pending"]
        overdue_tasks = []
        max_overdue_hours = 0
        has_escalated_task = False

        for t in pending_tasks:
            sched = t.scheduled_at.replace(tzinfo=timezone.utc) if t.scheduled_at.tzinfo is None else t.scheduled_at
            if sched < now:
                overdue_tasks.append(t)
                diff = int((now - sched).total_seconds() // 3600)
                if diff > max_overdue_hours:
                    max_overdue_hours = diff
                if t.is_escalated or (t.reschedule_count or 0) >= 2:
                    has_escalated_task = True

        # Check interaction responsiveness from activity log
        responsive_activity_types = {
            "call_completed", "call_connected", "inbound_call",
            "whatsapp_replied", "meeting_attended", "counselling_completed"
        }
        has_recent_response = False
        unanswered_count = 0
        counselling_attended = lead.status in [
            "Counselling Completed", "Application Started", "Application Submitted", "Admission Confirmed"
        ]

        for act in lead_acts:
            act_type = (act.activity_type or "").lower()
            act_created = act.created_at.replace(tzinfo=timezone.utc) if act.created_at.tzinfo is None else act.created_at

            if act_type in responsive_activity_types or "attended" in (act.title or "").lower():
                if (now - act_created).days <= 7:
                    has_recent_response = True
                counselling_attended = True
            elif "unanswered" in act_type or "no_answer" in act_type or "missed_call" in act_type:
                unanswered_count += 1

        # Application progress
        application_started = lead.status in [
            "Application Started", "Application Submitted", "Documents Pending", "Fee Pending", "Admission Confirmed"
        ]

        # Deadline proximity check
        deadline_days: int | None = None
        is_deadline_near = False
        target_deadline = admission_deadline

        if not target_deadline and lead.custom_fields and "admission_deadline" in lead.custom_fields:
            try:
                target_deadline = datetime.fromisoformat(lead.custom_fields["admission_deadline"])
                if target_deadline.tzinfo is None:
                    target_deadline = target_deadline.replace(tzinfo=timezone.utc)
            except Exception:
                target_deadline = None

        if target_deadline:
            diff_days = (target_deadline - now).days
            if diff_days >= 0:
                deadline_days = diff_days
                if diff_days <= config.deadline_threshold_days:
                    is_deadline_near = True

        # -------------------------------------------------------------------------
        # 3. SCORE CALCULATION
        # -------------------------------------------------------------------------
        score = 0
        factors: list[ScoreFactor] = []

        # (a) Baseline: Requested admission information
        score += config.enquiry_baseline
        factors.append(
            ScoreFactor(
                name="Admission Enquiry Inception",
                points=config.enquiry_baseline,
                reason="Candidate submitted verified contact record and program interest",
                impact_type="positive",
            )
        )

        # (b) Recent positive response
        if has_recent_response:
            score += config.recent_response
            factors.append(
                ScoreFactor(
                    name="Recent Engagement / Response",
                    points=config.recent_response,
                    reason="Candidate responded to counselor or engaged in interaction within last 7 days",
                    impact_type="positive",
                )
            )

        # (c) Attended counseling session
        if counselling_attended:
            score += config.counselling_completed
            factors.append(
                ScoreFactor(
                    name="Counselling Attended",
                    points=config.counselling_completed,
                    reason="Candidate completed academic or campus counseling session",
                    impact_type="positive",
                )
            )

        # (d) Application started
        if application_started:
            score += config.application_started
            factors.append(
                ScoreFactor(
                    name="Application Process Underway",
                    points=config.application_started,
                    reason="Student began admission application or submitted qualifying documents",
                    impact_type="positive",
                )
            )

        # (e) Deadline approaching
        if is_deadline_near and deadline_days is not None:
            score += config.approaching_deadline
            factors.append(
                ScoreFactor(
                    name="Admission Deadline Imminent",
                    points=config.approaching_deadline,
                    reason=f"Application / batch deadline is in {deadline_days} days",
                    impact_type="positive",
                )
            )

        # (f) High prior engagement
        if len(lead_acts) >= 3:
            score += config.high_engagement
            factors.append(
                ScoreFactor(
                    name="High Engagement History",
                    points=config.high_engagement,
                    reason=f"Recorded {len(lead_acts)} historical interactions in candidate profile",
                    impact_type="positive",
                )
            )

        # (g) Follow-up overdue (adds recovery urgency)
        if len(overdue_tasks) > 0 or (lead.status in ["New Enquiry", "Contact Pending"] and hours_since_creation > config.uncontacted_sla_hours and last_contact is None):
            score += config.followup_overdue
            factors.append(
                ScoreFactor(
                    name="Follow-Up Overdue / SLA Lapse",
                    points=config.followup_overdue,
                    reason="Scheduled follow-up is lapsed or SLA window breached",
                    impact_type="positive",
                )
            )

        # -------------------------------------------------------------------------
        # 4. NEGATIVE ADJUSTMENTS
        # -------------------------------------------------------------------------
        # (a) Unanswered follow-ups
        if unanswered_count >= 3:
            score += config.unresponsive_attempts_penalty
            factors.append(
                ScoreFactor(
                    name="Unresponsive Attempts",
                    points=config.unresponsive_attempts_penalty,
                    reason=f"{unanswered_count} logged contact attempts received no response",
                    impact_type="negative",
                )
            )

        # (b) Inactivity decay
        if days_inactive >= 28:
            score += config.severe_inactivity_penalty
            factors.append(
                ScoreFactor(
                    name="Severe Inactivity Decay",
                    points=config.severe_inactivity_penalty,
                    reason=f"No counselor engagement in {days_inactive} days (>=4 weeks)",
                    impact_type="negative",
                )
            )
        elif days_inactive >= 14:
            score += config.moderate_inactivity_penalty
            factors.append(
                ScoreFactor(
                    name="Extended Inactivity Decay",
                    points=config.moderate_inactivity_penalty,
                    reason=f"No counselor engagement in {days_inactive} days (>=2 weeks)",
                    impact_type="negative",
                )
            )

        # (c) Explicit lack of interest / Lost
        if lead.status in ["Lost", "Not Interested"]:
            score += config.lack_of_interest_penalty
            factors.append(
                ScoreFactor(
                    name="Dropped Pipeline Status",
                    points=config.lack_of_interest_penalty,
                    reason=f"Candidate marked as '{lead.status}' in pipeline",
                    impact_type="negative",
                )
            )

        clamped_score = max(0, min(100, score))

        # -------------------------------------------------------------------------
        # 5. RECOVERY CATEGORIZATION (7 CATEGORIES)
        # -------------------------------------------------------------------------
        # Categories:
        # - URGENT RECOVERY
        # - HIGH PRIORITY
        # - FOLLOW-UP DUE
        # - RE-ENGAGEMENT
        # - APPLICATION RECOVERY
        # - COUNSELLING RECOVERY
        # - HEALTHY PIPELINE

        is_uncontacted_sla_breach = (
            lead.status in ["New Enquiry", "Contact Pending"]
            and hours_since_creation >= config.uncontacted_sla_hours
            and last_contact is None
        )
        is_application_stalled = (
            lead.status in ["Application Started", "Documents Pending"]
            and days_inactive >= 3
        )
        is_counselling_missed = (
            lead.status == "Counselling Scheduled"
            and (days_inactive >= 2 or (any(t.task_type in ["Counseling", "Campus Visit"] and t.scheduled_at < now for t in pending_tasks)))
        )

        explanation_parts: list[str] = []
        action = ""

        # Priority Evaluation Hierarchy:
        if lead.status == "Admission Confirmed":
            category = "HEALTHY PIPELINE"
            explanation_parts.append("Admission confirmed and enrolled. No recovery action needed.")
            action = "Monitor onboarding and curriculum orientation schedule."

        elif max_overdue_hours >= config.critical_overdue_hours or has_escalated_task or (is_uncontacted_sla_breach and hours_since_creation >= 48):
            category = "URGENT RECOVERY"
            explanation_parts.append(f"Immediate action required: Overdue by {max_overdue_hours}h or uncontacted SLA breached for {hours_since_creation}h.")
            action = "Escalate to Senior Counsellor or Admission Manager for direct phone intervention today."

        elif is_counselling_missed:
            category = "COUNSELLING RECOVERY"
            explanation_parts.append("Counselling session was scheduled but the appointment elapsed without confirmation.")
            action = "Call student to reschedule campus counseling session or offer virtual consultation."

        elif is_application_stalled:
            category = "APPLICATION RECOVERY"
            explanation_parts.append(f"Application was started but has remained incomplete for {days_inactive} days.")
            action = "Send document checklist and assist with application form completion."

        elif len(overdue_tasks) > 0 or is_uncontacted_sla_breach:
            category = "FOLLOW-UP DUE"
            explanation_parts.append("Scheduled follow-up task or 24-hour first contact SLA has lapsed.")
            action = "Complete overdue follow-up call and record interaction outcome."

        elif clamped_score >= 65 or (counselling_attended and days_inactive >= 4) or is_deadline_near:
            category = "HIGH PRIORITY"
            explanation_parts.append(f"High-value admission opportunity with strong engagement ({clamped_score}/100) awaiting progression.")
            action = "Fast-track final admission counseling and issue provisional admission offer."

        elif days_inactive >= config.stalled_threshold_days and lead.status not in ["Lost", "Not Interested"]:
            category = "RE-ENGAGEMENT"
            explanation_parts.append(f"Candidate was previously active but has experienced no interaction for {days_inactive} days.")
            action = "Trigger personalized bilingual recovery sequence (WhatsApp/SMS) to re-engage student."

        else:
            category = "HEALTHY PIPELINE"
            explanation_parts.append("Candidate is progressing normally within standard response windows.")
            action = "Maintain scheduled follow-up cadence."

        explanation = " ".join(explanation_parts)

        return RecoveryScoreDetail(
            lead_id=lead.id,
            lead_name=full_name,
            recovery_score=clamped_score,
            recovery_category=category,
            is_eligible_for_outreach=lead.status != "Admission Confirmed" and not lead.is_opted_out,
            factors=factors,
            explanation=explanation,
            recommended_action=action,
            days_inactive=days_inactive,
            unanswered_followups_count=unanswered_count,
            deadline_proximity_days=deadline_days,
        )

    @classmethod
    async def recalculate_and_persist(
        cls,
        db: AsyncSession,
        lead: Lead,
        activities: Sequence[Activity] | None = None,
        tasks: Sequence[FollowupTask] | None = None,
    ) -> RecoveryScoreDetail:
        """Evaluate lead and persist recovery_score and recovery_category directly to the lead record."""
        # Load tasks if not provided
        if tasks is None:
            stmt_tasks = select(FollowupTask).where(
                and_(
                    FollowupTask.lead_id == lead.id,
                    FollowupTask.organisation_id == lead.organisation_id,
                )
            )
            res_tasks = await db.execute(stmt_tasks)
            tasks = res_tasks.scalars().all()

        detail = cls.evaluate_lead(lead=lead, activities=activities, tasks=tasks)
        lead.recovery_score = detail.recovery_score
        lead.recovery_category = detail.recovery_category
        await db.commit()
        await db.refresh(lead)
        return detail
