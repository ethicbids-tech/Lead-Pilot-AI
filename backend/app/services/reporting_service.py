from __future__ import annotations

import uuid
from collections import Counter
from datetime import datetime, timedelta, timezone

from sqlalchemy import and_, distinct, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.activity import Activity
from app.models.followup_task import FollowupTask
from app.models.lead import Lead
from app.models.membership import Membership
from app.models.user import User
from app.schemas.pipeline import PIPELINE_STAGES_ORDER
from app.schemas.reporting import (
    AdmissionFunnelReport,
    CounsellorScorecard,
    CourseMetric,
    DropReasonMetric,
    ExecutiveAdmissionReport,
    FunnelStageMetric,
    RecoveryImpactReport,
    SourceMetric,
)

# Core progressive stages in funnel sequence
FUNNEL_STAGES_SEQUENCE = [
    "New Enquiry",
    "Contacted",
    "Interested",
    "Counselling Scheduled",
    "Counselling Completed",
    "Application Started",
    "Application Submitted",
    "Admission Confirmed",
]


class ReportingService:
    @staticmethod
    async def get_funnel_metrics(
        db: AsyncSession, organisation_id: uuid.UUID
    ) -> AdmissionFunnelReport:
        """Calculate funnel conversion numbers and step drop-off rates across admission lifecycle."""
        # Query total count of leads by status
        stmt = (
            select(Lead.status, func.count(Lead.id))
            .where(and_(Lead.organisation_id == organisation_id, Lead.is_active == True))
            .group_by(Lead.status)
        )
        res = await db.execute(stmt)
        status_counts = dict(res.all())

        total_enquiries = sum(status_counts.values())
        admissions_confirmed = status_counts.get("Admission Confirmed", 0)
        overall_conversion = (
            round((admissions_confirmed / total_enquiries) * 100, 2)
            if total_enquiries > 0
            else 0.0
        )

        stages: list[FunnelStageMetric] = []
        prev_count = total_enquiries

        for stage in FUNNEL_STAGES_SEQUENCE:
            # Count leads currently in this stage OR any stage further down the funnel
            # Cumulative conversion modeling reflects true funnel progression
            stage_idx = FUNNEL_STAGES_SEQUENCE.index(stage)
            applicable_stages = set(FUNNEL_STAGES_SEQUENCE[stage_idx:])
            count = sum(status_counts.get(s, 0) for s in applicable_stages)

            pct_of_total = (
                round((count / total_enquiries) * 100, 1) if total_enquiries > 0 else 0.0
            )
            conv_from_prev = (
                round((count / prev_count) * 100, 1) if prev_count > 0 else 0.0
            )

            stages.append(
                FunnelStageMetric(
                    stage=stage,
                    count=count,
                    percentage_of_total=pct_of_total,
                    conversion_from_previous=conv_from_prev,
                )
            )
            prev_count = count

        return AdmissionFunnelReport(
            total_enquiries=total_enquiries,
            total_admissions=admissions_confirmed,
            overall_conversion_rate=overall_conversion,
            stages=stages,
        )

    @staticmethod
    async def get_source_metrics(
        db: AsyncSession, organisation_id: uuid.UUID
    ) -> list[SourceMetric]:
        """Aggregate lead generation volume and conversion rate by acquisition source."""
        stmt = (
            select(
                Lead.source,
                func.count(Lead.id).label("total"),
                func.count(Lead.id).filter(Lead.status == "Admission Confirmed").label("admitted"),
            )
            .where(and_(Lead.organisation_id == organisation_id, Lead.is_active == True))
            .group_by(Lead.source)
            .order_by(func.count(Lead.id).desc())
        )
        res = await db.execute(stmt)
        rows = res.all()

        metrics: list[SourceMetric] = []
        for src, total, admitted in rows:
            src_name = src or "Direct / Walk-in"
            conv = round((admitted / total) * 100, 2) if total > 0 else 0.0
            metrics.append(
                SourceMetric(
                    source=src_name,
                    total_leads=total,
                    admissions_confirmed=admitted,
                    conversion_rate=conv,
                )
            )
        return metrics

    @staticmethod
    async def get_course_metrics(
        db: AsyncSession, organisation_id: uuid.UUID
    ) -> list[CourseMetric]:
        """Aggregate program-level demand and confirmed admissions."""
        stmt = (
            select(
                Lead.course_of_interest,
                func.count(Lead.id).label("total"),
                func.count(Lead.id).filter(Lead.status == "Admission Confirmed").label("admitted"),
            )
            .where(and_(Lead.organisation_id == organisation_id, Lead.is_active == True))
            .group_by(Lead.course_of_interest)
            .order_by(func.count(Lead.id).desc())
        )
        res = await db.execute(stmt)
        rows = res.all()

        metrics: list[CourseMetric] = []
        for course, total, admitted in rows:
            c_name = course or "General Enquiry"
            conv = round((admitted / total) * 100, 2) if total > 0 else 0.0
            metrics.append(
                CourseMetric(
                    course=c_name,
                    total_enquiries=total,
                    admissions_confirmed=admitted,
                    conversion_rate=conv,
                )
            )
        return metrics

    @staticmethod
    async def get_counsellor_scorecards(
        db: AsyncSession, organisation_id: uuid.UUID
    ) -> list[CounsellorScorecard]:
        """Generate counsellor performance intelligence, SLA adherence, and conversion metrics."""
        now = datetime.now(timezone.utc)

        # 1. Fetch team members with their user info
        stmt_members = (
            select(Membership, User)
            .join(User, Membership.user_id == User.id)
            .where(
                and_(
                    Membership.organisation_id == organisation_id,
                    Membership.is_active == True,
                    Membership.role.in_(["counsellor", "admission_manager", "owner", "super_admin"]),
                )
            )
        )
        mem_res = await db.execute(stmt_members)
        member_pairs = mem_res.all()

        scorecards: list[CounsellorScorecard] = []

        for member, user in member_pairs:
            if not user:
                continue

            # Assigned leads
            stmt_leads = select(Lead).where(
                and_(
                    Lead.organisation_id == organisation_id,
                    Lead.assigned_to_id == user.id,
                    Lead.is_active == True,
                )
            )
            leads_res = await db.execute(stmt_leads)
            assigned_leads = list(leads_res.scalars().all())

            total_assigned = len(assigned_leads)
            admissions_confirmed = sum(1 for l in assigned_leads if l.status == "Admission Confirmed")
            conv_rate = (
                round((admissions_confirmed / total_assigned) * 100, 2)
                if total_assigned > 0
                else 0.0
            )

            # SLA Compliance: Contacted within 24h
            sla_contacted = 0
            contact_delays: list[float] = []

            for lead in assigned_leads:
                lead_created = lead.created_at
                if lead_created.tzinfo is None:
                    lead_created = lead_created.replace(tzinfo=timezone.utc)

                if lead.last_contacted_at:
                    contacted_at = lead.last_contacted_at
                    if contacted_at.tzinfo is None:
                        contacted_at = contacted_at.replace(tzinfo=timezone.utc)
                    diff_hours = (contacted_at - lead_created).total_seconds() / 3600
                    contact_delays.append(diff_hours)
                    if diff_hours <= 24:
                        sla_contacted += 1
                elif lead.status not in ["New Enquiry", "Contact Pending"]:
                    # Status transitioned, treat as contacted
                    sla_contacted += 1
                    contact_delays.append(12.0)

            sla_rate = (
                round((sla_contacted / total_assigned) * 100, 1)
                if total_assigned > 0
                else 100.0
            )
            avg_contact_hours = (
                round(sum(contact_delays) / len(contact_delays), 1)
                if contact_delays
                else 0.0
            )

            # Tasks statistics
            stmt_tasks = select(FollowupTask).where(
                and_(
                    FollowupTask.organisation_id == organisation_id,
                    FollowupTask.assigned_to_id == user.id,
                )
            )
            tasks_res = await db.execute(stmt_tasks)
            counsellor_tasks = list(tasks_res.scalars().all())

            completed_tasks = sum(1 for t in counsellor_tasks if t.status == "Completed")
            overdue_tasks = sum(
                1
                for t in counsellor_tasks
                if t.status == "Pending"
                and (
                    (t.scheduled_at.replace(tzinfo=timezone.utc) if t.scheduled_at.tzinfo is None else t.scheduled_at)
                    < now
                )
            )

            # Determine performance tier
            if total_assigned > 0 and (conv_rate >= 20.0 or (conv_rate >= 15.0 and sla_rate >= 80.0)):
                tier = "Top Performer"
            elif total_assigned > 0 and (conv_rate >= 10.0 or sla_rate >= 60.0):
                tier = "Strong"
            else:
                tier = "Needs Coaching" if total_assigned > 0 else "New / Onboarding"

            scorecards.append(
                CounsellorScorecard(
                    user_id=user.id,
                    counsellor_name=user.full_name,
                    counsellor_email=user.email,
                    role=member.role,
                    assigned_leads=total_assigned,
                    contacted_within_sla=sla_contacted,
                    sla_compliance_rate=sla_rate,
                    overdue_tasks_count=overdue_tasks,
                    completed_tasks_count=completed_tasks,
                    admissions_confirmed=admissions_confirmed,
                    conversion_rate=conv_rate,
                    avg_first_contact_hours=avg_contact_hours,
                    performance_tier=tier,
                )
            )

        # Sort by admissions confirmed desc
        scorecards.sort(key=lambda s: (s.admissions_confirmed, s.conversion_rate), reverse=True)
        return scorecards

    @staticmethod
    async def get_drop_reasons(
        db: AsyncSession, organisation_id: uuid.UUID
    ) -> list[DropReasonMetric]:
        """Aggregate candidate drop/lost reasons from audit logs and activity records."""
        # Query activities with metadata reason for drop stages
        stmt = (
            select(Activity)
            .where(
                and_(
                    Activity.organisation_id == organisation_id,
                    Activity.activity_type == "stage_transition",
                )
            )
        )
        res = await db.execute(stmt)
        activities = res.scalars().all()

        reason_counts: Counter[str] = Counter()

        for act in activities:
            meta = act.metadata_info or {}
            to_stage = meta.get("to_stage")
            if to_stage in ["Lost", "Not Interested"]:
                reason = meta.get("reason")
                if reason and len(reason.strip()) > 1:
                    reason_counts[reason.strip()] += 1

        total_drops = sum(reason_counts.values())
        drop_metrics: list[DropReasonMetric] = []

        if total_drops > 0:
            for reason, count in reason_counts.most_common():
                pct = round((count / total_drops) * 100, 1)
                drop_metrics.append(DropReasonMetric(reason=reason, count=count, percentage=pct))
        else:
            # Query leads currently marked Lost / Not Interested with notes if any
            stmt_lost_leads = select(Lead).where(
                and_(
                    Lead.organisation_id == organisation_id,
                    Lead.status.in_(["Lost", "Not Interested"]),
                )
            )
            l_res = await db.execute(stmt_lost_leads)
            lost_leads = l_res.scalars().all()
            for l in lost_leads:
                reason = "Not specified"
                if l.notes and "Reason:" in l.notes:
                    try:
                        reason = l.notes.split("Reason:")[1].split(")")[0].strip()
                    except Exception:
                        pass
                reason_counts[reason] += 1

            total_fallback = sum(reason_counts.values())
            for r, c in reason_counts.most_common():
                pct = round((c / max(1, total_fallback)) * 100, 1)
                drop_metrics.append(DropReasonMetric(reason=r, count=c, percentage=pct))

        return drop_metrics

    @staticmethod
    async def get_recovery_impact(
        db: AsyncSession, organisation_id: uuid.UUID
    ) -> RecoveryImpactReport:
        """Measure admission recovery ROI and reactivated pipeline conversions."""
        # 1. Total leads that have undergone recovery actions
        stmt_rec_leads = select(Lead).where(
            and_(
                Lead.organisation_id == organisation_id,
                Lead.recovery_status.is_not(None),
            )
        )
        rec_res = await db.execute(stmt_rec_leads)
        recovered_pool = list(rec_res.scalars().all())

        total_flagged = len(recovered_pool)

        # 2. Total recovery tasks initiated
        stmt_tasks = select(func.count(FollowupTask.id)).where(
            and_(
                FollowupTask.organisation_id == organisation_id,
                FollowupTask.is_recovery == True,
            )
        )
        tasks_res = await db.execute(stmt_tasks)
        tasks_initiated = tasks_res.scalar() or 0

        # 3. Leads reactivated (moved past New Enquiry or confirmed admission)
        reactivated = sum(
            1
            for l in recovered_pool
            if l.status in ["Contacted", "Interested", "Counselling Scheduled", "Counselling Completed", "Application Started", "Admission Confirmed"]
        )
        recovered_admissions = sum(1 for l in recovered_pool if l.status == "Admission Confirmed")

        rec_conv_rate = (
            round((recovered_admissions / total_flagged) * 100, 1)
            if total_flagged > 0
            else 0.0
        )

        # Estimated average fee value in Indian coaching/higher education: ~₹60,000 per admission
        estimated_rev = recovered_admissions * 60000

        return RecoveryImpactReport(
            total_at_risk_flagged=total_flagged,
            recovery_tasks_initiated=tasks_initiated,
            successfully_reactivated=reactivated,
            recovered_admissions=recovered_admissions,
            recovery_conversion_rate=rec_conv_rate,
            estimated_recovered_revenue_inr=estimated_rev,
        )

    @classmethod
    async def get_executive_report(
        cls, db: AsyncSession, organisation_id: uuid.UUID
    ) -> ExecutiveAdmissionReport:
        """Consolidate full executive admission performance analytics."""
        funnel = await cls.get_funnel_metrics(db, organisation_id)
        sources = await cls.get_source_metrics(db, organisation_id)
        courses = await cls.get_course_metrics(db, organisation_id)
        counsellors = await cls.get_counsellor_scorecards(db, organisation_id)
        drop_reasons = await cls.get_drop_reasons(db, organisation_id)
        recovery_impact = await cls.get_recovery_impact(db, organisation_id)

        return ExecutiveAdmissionReport(
            funnel=funnel,
            sources=sources,
            courses=courses,
            counsellors=counsellors,
            drop_reasons=drop_reasons,
            recovery_impact=recovery_impact,
        )
