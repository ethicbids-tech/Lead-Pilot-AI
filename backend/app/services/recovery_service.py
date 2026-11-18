from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Sequence

from sqlalchemy import and_, distinct, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.activity import Activity
from app.models.followup_task import FollowupTask
from app.models.lead import Lead
from app.models.user import User
from app.schemas.recovery import (
    CounsellingAwaitingItem,
    GenerateRecoveryTasksRequest,
    GenerateRecoveryTasksResponse,
    MissedLeadItem,
    OverdueRecoveryItem,
    RecoverySummary,
    StalledLeadItem,
    SuggestedRecoveryMessage,
)
from app.services.activity_service import ActivityService


class RecoveryService:
    @staticmethod
    async def get_missed_leads(
        db: AsyncSession, organisation_id: uuid.UUID, hours: int = 24
    ) -> list[MissedLeadItem]:
        """Find leads in early inquiry stages with zero contact or activities past the SLA window."""
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(hours=hours)

        # Query leads in New Enquiry or Contact Pending created before cutoff
        stmt = (
            select(Lead)
            .where(
                and_(
                    Lead.organisation_id == organisation_id,
                    Lead.is_active == True,
                    Lead.status.in_(["New Enquiry", "Contact Pending"]),
                    Lead.created_at <= cutoff,
                    Lead.last_contacted_at.is_(None),
                )
            )
            .options(selectinload(Lead.assigned_to), selectinload(Lead.activities))
            .order_by(Lead.created_at.asc())
        )
        result = await db.execute(stmt)
        leads = result.scalars().all()

        missed: list[MissedLeadItem] = []
        for lead in leads:
            # Check if there are truly no logged outbound activities
            has_outreach = False
            for act in lead.activities:
                if (act.activity_type or "").lower() in ["call", "whatsapp", "email", "sms", "counselling"]:
                    has_outreach = True
                    break

            if not has_outreach:
                lead_created = lead.created_at
                if lead_created.tzinfo is None:
                    lead_created = lead_created.replace(tzinfo=timezone.utc)
                hours_uncontacted = max(0, int((now - lead_created).total_seconds() // 3600))
                assigned_name = lead.assigned_to.full_name if lead.assigned_to else None

                missed.append(
                    MissedLeadItem(
                        lead_id=lead.id,
                        first_name=lead.first_name,
                        last_name=lead.last_name,
                        phone=lead.phone,
                        email=lead.email,
                        course_of_interest=lead.course_of_interest,
                        created_at=lead_created,
                        hours_uncontacted=hours_uncontacted,
                        assigned_to_name=assigned_name,
                    )
                )

        return missed

    @staticmethod
    async def get_overdue_tasks(
        db: AsyncSession, organisation_id: uuid.UUID
    ) -> list[OverdueRecoveryItem]:
        """Find pending follow-up tasks whose scheduled time has lapsed."""
        now = datetime.now(timezone.utc)

        stmt = (
            select(FollowupTask)
            .where(
                and_(
                    FollowupTask.organisation_id == organisation_id,
                    FollowupTask.status == "Pending",
                    FollowupTask.scheduled_at < now,
                )
            )
            .options(
                selectinload(FollowupTask.lead),
                selectinload(FollowupTask.assigned_to),
            )
            .order_by(FollowupTask.scheduled_at.asc())
        )
        result = await db.execute(stmt)
        tasks = result.scalars().all()

        overdue_items: list[OverdueRecoveryItem] = []
        for task in tasks:
            sched = task.scheduled_at
            if sched.tzinfo is None:
                sched = sched.replace(tzinfo=timezone.utc)
            hours_overdue = max(0, int((now - sched).total_seconds() // 3600))

            if hours_overdue >= 48 or task.reschedule_count >= 2 or task.is_escalated:
                severity = "critical"
            elif hours_overdue >= 24:
                severity = "urgent"
            else:
                severity = "high"

            lead_name = f"{task.lead.first_name} {task.lead.last_name or ''}".strip() if task.lead else "Unknown"
            lead_phone = task.lead.phone if task.lead else ""
            course = task.lead.course_of_interest if task.lead else None
            assigned_name = task.assigned_to.full_name if task.assigned_to else None

            overdue_items.append(
                OverdueRecoveryItem(
                    task_id=task.id,
                    lead_id=task.lead_id,
                    lead_name=lead_name,
                    lead_phone=lead_phone,
                    course_of_interest=course,
                    task_title=task.title,
                    scheduled_at=sched,
                    hours_overdue=hours_overdue,
                    severity=severity,
                    assigned_to_name=assigned_name,
                    reschedule_count=task.reschedule_count,
                )
            )

        return overdue_items

    @staticmethod
    async def get_stalled_leads(
        db: AsyncSession, organisation_id: uuid.UUID, days: int = 7
    ) -> list[StalledLeadItem]:
        """Find leads in active stages that have experienced no interaction in over `days` days."""
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(days=days)

        active_stages = [
            "Contacted",
            "Interested",
            "Counselling Scheduled",
            "Follow-up Required",
            "Documents Pending",
        ]

        stmt = (
            select(Lead)
            .where(
                and_(
                    Lead.organisation_id == organisation_id,
                    Lead.is_active == True,
                    Lead.status.in_(active_stages),
                    or_(
                        and_(Lead.last_contacted_at.is_not(None), Lead.last_contacted_at <= cutoff),
                        and_(Lead.last_contacted_at.is_(None), Lead.updated_at <= cutoff),
                    ),
                )
            )
            .options(selectinload(Lead.assigned_to))
            .order_by(Lead.updated_at.asc())
        )
        result = await db.execute(stmt)
        leads = result.scalars().all()

        stalled: list[StalledLeadItem] = []
        for lead in leads:
            ref_time = lead.last_contacted_at or lead.updated_at or lead.created_at
            if ref_time.tzinfo is None:
                ref_time = ref_time.replace(tzinfo=timezone.utc)
            days_inactive = max(0, int((now - ref_time).total_seconds() // 86400))
            full_name = f"{lead.first_name} {lead.last_name or ''}".strip()
            assigned_name = lead.assigned_to.full_name if lead.assigned_to else None

            stalled.append(
                StalledLeadItem(
                    lead_id=lead.id,
                    name=full_name,
                    phone=lead.phone,
                    course_of_interest=lead.course_of_interest,
                    status=lead.status,
                    days_inactive=days_inactive,
                    last_activity_at=ref_time,
                    assigned_to_name=assigned_name,
                )
            )

        return stalled

    @staticmethod
    async def get_counselling_awaiting_recovery(
        db: AsyncSession, organisation_id: uuid.UUID
    ) -> list[CounsellingAwaitingItem]:
        """Find leads scheduled for counselling where the event date has passed without confirmation."""
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(hours=12)

        stmt = (
            select(Lead)
            .where(
                and_(
                    Lead.organisation_id == organisation_id,
                    Lead.is_active == True,
                    Lead.status == "Counselling Scheduled",
                    Lead.updated_at <= cutoff,
                )
            )
            .options(selectinload(Lead.assigned_to))
            .order_by(Lead.updated_at.asc())
        )
        result = await db.execute(stmt)
        leads = result.scalars().all()

        awaiting: list[CounsellingAwaitingItem] = []
        for lead in leads:
            ref_time = lead.updated_at
            if ref_time.tzinfo is None:
                ref_time = ref_time.replace(tzinfo=timezone.utc)
            days_overdue = max(0, int((now - ref_time).total_seconds() // 86400))
            full_name = f"{lead.first_name} {lead.last_name or ''}".strip()
            assigned_name = lead.assigned_to.full_name if lead.assigned_to else None

            awaiting.append(
                CounsellingAwaitingItem(
                    lead_id=lead.id,
                    name=full_name,
                    phone=lead.phone,
                    course_of_interest=lead.course_of_interest,
                    scheduled_time=ref_time,
                    days_overdue=days_overdue,
                    assigned_to_name=assigned_name,
                )
            )

        return awaiting

    @classmethod
    async def get_recovery_summary(
        cls, db: AsyncSession, organisation_id: uuid.UUID
    ) -> RecoverySummary:
        """Compute aggregated recovery metrics for executive dashboards."""
        missed = await cls.get_missed_leads(db, organisation_id, hours=24)
        overdue = await cls.get_overdue_tasks(db, organisation_id)
        stalled = await cls.get_stalled_leads(db, organisation_id, days=7)
        counselling = await cls.get_counselling_awaiting_recovery(db, organisation_id)

        # Count active total leads in org
        stmt_total = select(func.count(Lead.id)).where(
            and_(Lead.organisation_id == organisation_id, Lead.is_active == True)
        )
        total_leads_res = await db.execute(stmt_total)
        total_leads = total_leads_res.scalar() or 0

        # Unique at-risk leads
        at_risk_lead_ids = set([item.lead_id for item in missed])
        at_risk_lead_ids.update([item.lead_id for item in overdue])
        at_risk_lead_ids.update([item.lead_id for item in stalled])
        at_risk_lead_ids.update([item.lead_id for item in counselling])
        total_at_risk = len(at_risk_lead_ids)

        # Health score: 100 minus penalty proportional to at-risk fraction
        if total_leads > 0:
            risk_pct = (total_at_risk / total_leads) * 100
            health_score = max(5, int(100 - risk_pct))
        else:
            health_score = 100

        # Estimated recoverable admissions (e.g., conservatively 25% of recovered at-risk leads convert)
        estimated_recoverable = max(0, int(total_at_risk * 0.25))

        return RecoverySummary(
            missed_leads_count=len(missed),
            overdue_tasks_count=len(overdue),
            stalled_leads_count=len(stalled),
            counselling_awaiting_count=len(counselling),
            total_at_risk=total_at_risk,
            recovery_health_score=health_score,
            estimated_recoverable_admissions=estimated_recoverable,
        )

    @classmethod
    async def generate_recovery_actions(
        cls,
        db: AsyncSession,
        organisation_id: uuid.UUID,
        user_id: uuid.UUID,
        request: GenerateRecoveryTasksRequest,
    ) -> GenerateRecoveryTasksResponse:
        """Auto-generate recovery tasks and contextual bilingual reactivation copy for at-risk leads."""
        target_leads: list[Lead] = []

        if request.lead_ids:
            stmt = select(Lead).where(
                and_(
                    Lead.organisation_id == organisation_id,
                    Lead.id.in_(request.lead_ids),
                    Lead.is_active == True,
                )
            ).options(selectinload(Lead.assigned_to))
            res = await db.execute(stmt)
            target_leads = list(res.scalars().all())
        else:
            # If no explicit IDs, collect all missed, stalled, and awaiting leads
            missed = await cls.get_missed_leads(db, organisation_id, hours=24)
            stalled = await cls.get_stalled_leads(db, organisation_id, days=7)
            counselling = await cls.get_counselling_awaiting_recovery(db, organisation_id)

            ids_to_fetch = set([m.lead_id for m in missed] + [s.lead_id for s in stalled] + [c.lead_id for c in counselling])
            if ids_to_fetch:
                stmt = select(Lead).where(
                    and_(
                        Lead.organisation_id == organisation_id,
                        Lead.id.in_(ids_to_fetch),
                        Lead.is_active == True,
                    )
                ).options(selectinload(Lead.assigned_to))
                res = await db.execute(stmt)
                target_leads = list(res.scalars().all())

        now = datetime.now(timezone.utc)
        created_tasks: list[uuid.UUID] = []
        suggested_messages: list[SuggestedRecoveryMessage] = []

        for lead in target_leads:
            course = lead.course_of_interest or "your chosen program"
            lead_name = f"{lead.first_name} {lead.last_name or ''}".strip()
            assignee = request.assigned_to_id or lead.assigned_to_id or user_id

            # Create prioritized recovery follow-up task
            task = FollowupTask(
                organisation_id=organisation_id,
                lead_id=lead.id,
                assigned_to_id=assignee,
                created_by_id=user_id,
                title=f"Admission Recovery: Reconnect with {lead.first_name} ({course})",
                task_type="Admission Recovery Call",
                scheduled_at=now + timedelta(hours=2),
                priority="Urgent",
                is_recovery=True,
            )
            db.add(task)
            await db.flush()
            created_tasks.append(task.id)

            # Update lead recovery status
            lead.recovery_status = "recovery_scheduled"

            # Create bilingual reactivation templates
            en_text = (
                f"Hello {lead.first_name}, this is LeadPilot Admissions regarding your interest in {course}. "
                f"We noticed we missed speaking with you earlier. Would you have 5 minutes today for a quick curriculum counseling call? "
                f"Reply STOP to opt out."
            )
            ta_text = (
                f"வணக்கம் {lead.first_name}, {course} சேர்க்கை குறித்து உங்களை தொடர்பு கொள்கிறோம். "
                f"உங்களுக்கு தகுந்த நேரத்தை தெரிவித்தால் எங்களது கல்வி ஆலோசகர் தொடர்பு கொள்வார். "
                f"தொடர்பை நிறுத்த STOP என பதிலளிக்கவும்."
            )

            suggested_messages.append(
                SuggestedRecoveryMessage(
                    lead_id=lead.id,
                    lead_name=lead_name,
                    language="en",
                    suggested_text=en_text,
                    channel="whatsapp",
                )
            )
            suggested_messages.append(
                SuggestedRecoveryMessage(
                    lead_id=lead.id,
                    lead_name=lead_name,
                    language="ta",
                    suggested_text=ta_text,
                    channel="whatsapp",
                )
            )

            # Log recovery activity
            act_service = ActivityService(db)
            await act_service.log_activity(
                organisation_id=organisation_id,
                lead_id=lead.id,
                user_id=user_id,
                activity_type="recovery_task_scheduled",
                title="Admission Recovery Task Initiated",
                description=f"Generated recovery task: {task.title}",
                metadata_info={"task_id": str(task.id), "category": request.category},
            )

        await db.commit()

        return GenerateRecoveryTasksResponse(
            tasks_created=len(created_tasks),
            recovery_task_ids=created_tasks,
            suggested_messages=suggested_messages,
        )
