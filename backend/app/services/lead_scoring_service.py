from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.activity import Activity
from app.models.lead import Lead
from app.schemas.recovery import LeadScoreExplanation, ScoreFactor

# High-intent educational keywords in Indian higher education & coaching
HIGH_INTENT_COURSES = {
    "mbbs", "neet", "jee", "iit", "engineering", "btech", "mtech",
    "mba", "data science", "ai", "artificial intelligence", "machine learning",
    "nursing", "upsc", "civil services", "ias", "ca", "chartered accountancy",
    "bca", "mca", "law", "llb", "pharmacy", "bpharm", "aviation", "cyber security"
}


def is_high_intent_course(course: str | None) -> bool:
    if not course:
        return False
    normalized = course.lower().strip()
    return any(keyword in normalized for keyword in HIGH_INTENT_COURSES)


class LeadScoringService:
    @staticmethod
    def calculate_score(lead: Lead, activities: list[Activity] | None = None) -> LeadScoreExplanation:
        factors: list[ScoreFactor] = []
        score = 10  # Baseline for any verified enquiry
        factors.append(
            ScoreFactor(
                name="Baseline Enquiry",
                points=10,
                reason="Verified contact record initiated in admission portal",
                impact_type="positive",
            )
        )

        # 1. Profile Completeness
        if lead.email and "@" in lead.email:
            score += 5
            factors.append(
                ScoreFactor(
                    name="Email Provided",
                    points=5,
                    reason="Direct electronic correspondence address verified",
                    impact_type="positive",
                )
            )

        if lead.course_of_interest and len(lead.course_of_interest.strip()) > 1:
            score += 10
            factors.append(
                ScoreFactor(
                    name="Target Course Declared",
                    points=10,
                    reason=f"Candidate declared interest in '{lead.course_of_interest}'",
                    impact_type="positive",
                )
            )

        # 2. High-Intent Course Match
        if is_high_intent_course(lead.course_of_interest):
            score += 15
            factors.append(
                ScoreFactor(
                    name="High-Intent Course Category",
                    points=15,
                    reason="Course belongs to high-conversion vocational or professional category",
                    impact_type="positive",
                )
            )

        # 3. Channel Responsiveness & Activity Analysis
        lead_activities = activities if activities is not None else (lead.activities if hasattr(lead, "activities") else [])
        has_responsive_interaction = False
        has_any_interaction = False

        if lead_activities:
            for act in lead_activities:
                act_type = (act.activity_type or "").lower()
                act_title = (act.title or "").lower()
                has_any_interaction = True

                if any(k in act_type or k in act_title for k in [
                    "call_completed", "call_connected", "answered", "inbound", "meeting", "attended", "replied"
                ]):
                    has_responsive_interaction = True
                    break

        if has_responsive_interaction:
            score += 25
            factors.append(
                ScoreFactor(
                    name="Active Engagement & Call Response",
                    points=25,
                    reason="Candidate has answered phone inquiries or actively engaged with counsellor",
                    impact_type="positive",
                )
            )
        elif has_any_interaction:
            score += 10
            factors.append(
                ScoreFactor(
                    name="Outreach Underway",
                    points=10,
                    reason="Counselling outreach logged, awaiting candidate response",
                    impact_type="positive",
                )
            )

        # 4. Pipeline Stage Advancement
        stage = lead.status or "New Enquiry"
        if stage in ["Counselling Completed", "Application Initiated", "Documents Received", "Fee Pending", "Admission Confirmed"]:
            score += 25
            factors.append(
                ScoreFactor(
                    name="Counselling Completed",
                    points=25,
                    reason="Candidate attended complete admission counseling session",
                    impact_type="positive",
                )
            )
        elif stage == "Counselling Scheduled":
            score += 10
            factors.append(
                ScoreFactor(
                    name="Counselling Scheduled",
                    points=10,
                    reason="Candidate locked in an appointment with faculty / counsellor",
                    impact_type="positive",
                )
            )

        # 5. Application Commitment
        if stage in ["Application Initiated", "Documents Received", "Fee Pending", "Admission Confirmed"]:
            score += 20
            factors.append(
                ScoreFactor(
                    name="Application Process Begun",
                    points=20,
                    reason="Candidate has submitted admission application or academic documents",
                    impact_type="positive",
                )
            )

        # 6. Lost / Not Interested Penalty
        if stage in ["Lost", "Not Interested"]:
            score = min(score, 10)
            factors.append(
                ScoreFactor(
                    name="Drop Status Deduction",
                    points=-50,
                    reason=f"Candidate marked as '{stage}' in pipeline",
                    impact_type="negative",
                )
            )

        # 7. Inactivity Decay Penalty
        now = datetime.now(timezone.utc)
        reference_time = lead.last_contacted_at or lead.updated_at or lead.created_at
        if reference_time:
            if reference_time.tzinfo is None:
                reference_time = reference_time.replace(tzinfo=timezone.utc)
            days_inactive = (now - reference_time).days
            if days_inactive >= 28:
                penalty = 40
                score -= penalty
                factors.append(
                    ScoreFactor(
                        name="Critical Inactivity Decay",
                        points=-penalty,
                        reason=f"No engagement logged in {days_inactive} days (>4 weeks)",
                        impact_type="negative",
                    )
                )
            elif days_inactive >= 21:
                penalty = 30
                score -= penalty
                factors.append(
                    ScoreFactor(
                        name="Severe Inactivity Decay",
                        points=-penalty,
                        reason=f"No engagement logged in {days_inactive} days (>3 weeks)",
                        impact_type="negative",
                    )
                )
            elif days_inactive >= 14:
                penalty = 20
                score -= penalty
                factors.append(
                    ScoreFactor(
                        name="Moderate Inactivity Decay",
                        points=-penalty,
                        reason=f"No engagement logged in {days_inactive} days (>2 weeks)",
                        impact_type="negative",
                    )
                )
            elif days_inactive >= 7:
                penalty = 10
                score -= penalty
                factors.append(
                    ScoreFactor(
                        name="Inactivity Decay Warning",
                        points=-penalty,
                        reason=f"No engagement logged in {days_inactive} days (>1 week)",
                        impact_type="negative",
                    )
                )

        # Score clamp
        clamped_score = max(0, min(100, score))

        # Priority categorization
        if clamped_score >= 75:
            priority = "Hot"
        elif clamped_score >= 40:
            priority = "Warm"
        else:
            priority = "Cold"

        # Actionable recommendation
        if clamped_score >= 75:
            action = "Fast-track application assistance and schedule final document verification call."
            summary = "High conversion likelihood. Candidate has demonstrated consistent engagement and program alignment."
        elif clamped_score >= 40:
            action = "Trigger personalized course curriculum overview or offer an in-person campus visit slot."
            summary = "Moderate conversion potential. Candidate requires personalized engagement to advance to counseling."
        else:
            action = "Enroll candidate into recovery reactivation sequence or verify contact details via WhatsApp."
            summary = "Low engagement or dormant enquiry. High risk of admission abandonment without intervention."

        full_name = f"{lead.first_name} {lead.last_name or ''}".strip()

        return LeadScoreExplanation(
            lead_id=lead.id,
            lead_name=full_name,
            score=clamped_score,
            priority=priority,
            factors=factors,
            summary=summary,
            recommended_action=action,
        )

    @classmethod
    async def recalculate_and_update(
        cls, db: AsyncSession, lead: Lead, activities: list[Activity] | None = None
    ) -> LeadScoreExplanation:
        explanation = cls.calculate_score(lead, activities)
        lead.score = explanation.score
        lead.priority = explanation.priority
        await db.commit()
        await db.refresh(lead)
        return explanation
