from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Sequence

from sqlalchemy import and_, distinct, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.ai.factory import get_llm_provider
from app.models.activity import Activity
from app.models.ai_generation import AIGeneration
from app.models.followup_task import FollowupTask
from app.models.lead import Lead
from app.models.organisation import Organisation
from app.models.user import User
from app.schemas.recovery import (
    CounsellingAwaitingItem,
    GenerateRecoveryTasksRequest,
    GenerateRecoveryTasksResponse,
    MissedLeadItem,
    OverdueRecoveryItem,
    RecoveryActionRequest,
    RecoveryActionResponse,
    RecoveryAnalyticsResponse,
    RecoveryGenerateMessageRequest,
    RecoveryGenerateMessageResponse,
    RecoveryLeadDetail,
    RecoveryOverview,
    RecoveryQueueItem,
    RecoveryQueueResponse,
    RecoveryRecommendationResponse,
    RecoveryScoreDetail,
    RecoverySummary,
    StalledLeadItem,
    SuggestedRecoveryMessage,
)
from app.services.activity_service import ActivityService
from app.services.recovery_scoring_service import RecoveryScoringService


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

    @classmethod
    async def get_recovery_overview(
        cls, db: AsyncSession, organisation_id: uuid.UUID
    ) -> RecoveryOverview:
        """Aggregated high-level count of leads across all 7 Recovery Categories."""
        stmt = (
            select(Lead)
            .where(and_(Lead.organisation_id == organisation_id, Lead.is_active == True))
            .options(selectinload(Lead.activities))
        )
        leads_res = await db.execute(stmt)
        leads = list(leads_res.scalars().all())

        # Load all pending tasks for this org
        stmt_tasks = select(FollowupTask).where(
            and_(FollowupTask.organisation_id == organisation_id, FollowupTask.status == "Pending")
        )
        tasks_res = await db.execute(stmt_tasks)
        all_tasks = list(tasks_res.scalars().all())
        tasks_by_lead: dict[uuid.UUID, list[FollowupTask]] = {}
        for t in all_tasks:
            tasks_by_lead.setdefault(t.lead_id, []).append(t)

        counts = {
            "URGENT RECOVERY": 0,
            "HIGH PRIORITY": 0,
            "FOLLOW-UP DUE": 0,
            "RE-ENGAGEMENT": 0,
            "APPLICATION RECOVERY": 0,
            "COUNSELLING RECOVERY": 0,
            "HEALTHY PIPELINE": 0,
        }

        for lead in leads:
            lead_tasks = tasks_by_lead.get(lead.id, [])
            eval_res = RecoveryScoringService.evaluate_lead(lead, activities=lead.activities, tasks=lead_tasks)
            # Update cache on model
            lead.recovery_score = eval_res.recovery_score
            lead.recovery_category = eval_res.recovery_category
            counts[eval_res.recovery_category] = counts.get(eval_res.recovery_category, 0) + 1

        await db.commit()

        total_leads = len(leads)
        total_at_risk = sum(
            counts[c] for c in counts if c != "HEALTHY PIPELINE"
        )

        if total_leads > 0:
            risk_pct = (total_at_risk / total_leads) * 100
            health_score = max(5, int(100 - risk_pct))
        else:
            health_score = 100

        estimated_recoverable = max(0, int(total_at_risk * 0.25))

        return RecoveryOverview(
            urgent_recovery_count=counts["URGENT RECOVERY"],
            high_priority_count=counts["HIGH PRIORITY"],
            followup_due_count=counts["FOLLOW-UP DUE"],
            re_engagement_count=counts["RE-ENGAGEMENT"],
            application_recovery_count=counts["APPLICATION RECOVERY"],
            counselling_recovery_count=counts["COUNSELLING RECOVERY"],
            healthy_pipeline_count=counts["HEALTHY PIPELINE"],
            total_at_risk=total_at_risk,
            recovery_health_score=health_score,
            estimated_recoverable_admissions=estimated_recoverable,
        )

    @classmethod
    async def get_recovery_queue(
        cls,
        db: AsyncSession,
        organisation_id: uuid.UUID,
        category: str | None = None,
        course: str | None = None,
        counsellor_id: uuid.UUID | None = None,
        source: str | None = None,
        min_score: int | None = None,
        max_score: int | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
        sort_by: str = "recovery_score",
        sort_order: str = "desc",
    ) -> RecoveryQueueResponse:
        """Fetch unified, filtered, and sorted recovery queue for counselors and managers."""
        # Query active leads
        query = (
            select(Lead)
            .where(and_(Lead.organisation_id == organisation_id, Lead.is_active == True))
            .options(selectinload(Lead.assigned_to), selectinload(Lead.activities))
        )

        # Apply filters
        if category and category.lower() != "all":
            norm_category = category.strip().upper()
            query = query.where(Lead.recovery_category == norm_category)
        if course:
            query = query.where(Lead.course_of_interest.ilike(f"%{course}%"))
        if counsellor_id:
            query = query.where(Lead.assigned_to_id == counsellor_id)
        if source:
            query = query.where(Lead.source.ilike(f"%{source}%"))
        if min_score is not None:
            query = query.where(Lead.recovery_score >= min_score)
        if max_score is not None:
            query = query.where(Lead.recovery_score <= max_score)
        if search:
            s = f"%{search.strip()}%"
            query = query.where(
                or_(
                    Lead.first_name.ilike(s),
                    Lead.last_name.ilike(s),
                    Lead.phone.ilike(s),
                    Lead.email.ilike(s),
                )
            )

        # Sorting
        if sort_by == "recovery_score":
            sort_col = Lead.recovery_score.desc() if sort_order == "desc" else Lead.recovery_score.asc()
        elif sort_by == "last_contacted_at":
            sort_col = Lead.last_contacted_at.desc() if sort_order == "desc" else Lead.last_contacted_at.asc()
        else:
            sort_col = Lead.created_at.desc() if sort_order == "desc" else Lead.created_at.asc()

        query = query.order_by(sort_col)

        # Execute
        res = await db.execute(query)
        all_matched = list(res.scalars().all())

        # Load tasks for leads in queue
        lead_ids = [l.id for l in all_matched]
        tasks_by_lead: dict[uuid.UUID, list[FollowupTask]] = {}
        if lead_ids:
            t_stmt = select(FollowupTask).where(
                and_(FollowupTask.organisation_id == organisation_id, FollowupTask.lead_id.in_(lead_ids))
            )
            t_res = await db.execute(t_stmt)
            for t in t_res.scalars().all():
                tasks_by_lead.setdefault(t.lead_id, []).append(t)

        now = datetime.now(timezone.utc)
        items: list[RecoveryQueueItem] = []

        for lead in all_matched:
            # Re-evaluate to ensure freshest data
            lead_tasks = tasks_by_lead.get(lead.id, [])
            eval_res = RecoveryScoringService.evaluate_lead(lead, activities=lead.activities, tasks=lead_tasks)

            lead_name = f"{lead.first_name} {lead.last_name or ''}".strip()
            counsellor_name = lead.assigned_to.full_name if lead.assigned_to else None

            last_contact = lead.last_contacted_at
            if last_contact and last_contact.tzinfo is None:
                last_contact = last_contact.replace(tzinfo=timezone.utc)
            ref_time = last_contact or (lead.created_at.replace(tzinfo=timezone.utc) if lead.created_at.tzinfo is None else lead.created_at)
            days_inactive = max(0, int((now - ref_time).total_seconds() // 86400))

            items.append(
                RecoveryQueueItem(
                    lead_id=lead.id,
                    student_name=lead_name,
                    phone=lead.phone,
                    email=lead.email,
                    course=lead.course_of_interest,
                    source=lead.source,
                    pipeline_stage=lead.status,
                    recovery_category=eval_res.recovery_category,
                    recovery_score=eval_res.recovery_score,
                    last_contact_date=last_contact,
                    days_inactive=days_inactive,
                    assigned_counsellor_id=lead.assigned_to_id,
                    assigned_counsellor_name=counsellor_name,
                    recommended_action=eval_res.recommended_action,
                    is_eligible_for_outreach=eval_res.is_eligible_for_outreach,
                    is_opted_out=lead.is_opted_out,
                )
            )

        # Pagination
        total = len(items)
        offset = (page - 1) * page_size
        paginated_items = items[offset : offset + page_size]
        total_pages = max(1, (total + page_size - 1) // page_size)

        return RecoveryQueueResponse(
            items=paginated_items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    @classmethod
    async def get_recovery_lead_detail(
        cls, db: AsyncSession, organisation_id: uuid.UUID, lead_id: uuid.UUID
    ) -> RecoveryLeadDetail:
        """Detailed recovery dossier for an individual student."""
        stmt = (
            select(Lead)
            .where(and_(Lead.id == lead_id, Lead.organisation_id == organisation_id))
            .options(selectinload(Lead.assigned_to), selectinload(Lead.activities))
        )
        res = await db.execute(stmt)
        lead = res.scalar_one_or_none()
        if not lead:
            raise ValueError("Lead not found in organisation")

        # Load tasks
        t_stmt = (
            select(FollowupTask)
            .where(and_(FollowupTask.lead_id == lead.id, FollowupTask.organisation_id == organisation_id))
            .order_by(FollowupTask.scheduled_at.desc())
        )
        t_res = await db.execute(t_stmt)
        tasks = list(t_res.scalars().all())

        score_detail = RecoveryScoringService.evaluate_lead(lead, activities=lead.activities, tasks=tasks)

        # Format activities
        acts_data = [
            {
                "id": str(a.id),
                "activity_type": a.activity_type,
                "title": a.title,
                "description": a.description,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in lead.activities
        ]

        tasks_data = [
            {
                "id": str(t.id),
                "title": t.title,
                "task_type": t.task_type,
                "status": t.status,
                "priority": t.priority,
                "scheduled_at": t.scheduled_at.isoformat() if t.scheduled_at else None,
                "is_escalated": t.is_escalated,
                "reschedule_count": t.reschedule_count,
            }
            for t in tasks
        ]

        # Dynamic factual recommendation
        full_name = f"{lead.first_name} {lead.last_name or ''}".strip()
        course_name = lead.course_of_interest or "the selected curriculum"
        if lead.is_opted_out:
            dynamic_rec = f"Student {full_name} has requested to opt out. Do not contact."
        elif score_detail.recovery_category == "URGENT RECOVERY":
            dynamic_rec = f"Call {full_name} immediately regarding {course_name}. Outstanding follow-up has lapsed and candidate is at high risk of dropping out."
        elif score_detail.recovery_category == "COUNSELLING RECOVERY":
            dynamic_rec = f"Counselling appointment for {full_name} elapsed. Contact candidate to reschedule campus or virtual counseling."
        elif score_detail.recovery_category == "APPLICATION RECOVERY":
            dynamic_rec = f"{full_name} started their application for {course_name} {score_detail.days_inactive} days ago. Offer assistance with document verification."
        else:
            dynamic_rec = f"Re-engage {full_name} with personalized {course_name} curriculum highlights."

        return RecoveryLeadDetail(
            lead_id=lead.id,
            student_name=full_name,
            phone=lead.phone,
            email=lead.email,
            course=lead.course_of_interest,
            pipeline_stage=lead.status,
            assigned_counsellor_id=lead.assigned_to_id,
            assigned_counsellor_name=lead.assigned_to.full_name if lead.assigned_to else None,
            is_opted_out=lead.is_opted_out,
            score_detail=score_detail,
            activities=acts_data,
            tasks=tasks_data,
            dynamic_recommendation=dynamic_rec,
        )

    @classmethod
    async def execute_recovery_action(
        cls,
        db: AsyncSession,
        organisation_id: uuid.UUID,
        user_id: uuid.UUID,
        lead_id: uuid.UUID,
        request: RecoveryActionRequest,
    ) -> RecoveryActionResponse:
        """Perform direct counselor recovery actions from the workspace."""
        stmt = select(Lead).where(and_(Lead.id == lead_id, Lead.organisation_id == organisation_id))
        res = await db.execute(stmt)
        lead = res.scalar_one_or_none()
        if not lead:
            raise ValueError("Lead not found in organisation")

        now = datetime.now(timezone.utc)
        act_service = ActivityService(db)
        logged_activity = None
        action_desc = ""

        if request.action_type == "assign_counsellor":
            if not request.assigned_to_id:
                raise ValueError("assigned_to_id is required for assign_counsellor action")
            lead.assigned_to_id = request.assigned_to_id
            action_desc = "Counsellor assigned to student for recovery"
            logged_activity = await act_service.log_activity(
                organisation_id=organisation_id,
                lead_id=lead.id,
                user_id=user_id,
                activity_type="counsellor_assigned",
                title="Counsellor Assigned",
                description=action_desc,
                metadata_info={"assigned_to_id": str(request.assigned_to_id)},
            )

        elif request.action_type == "schedule_followup":
            sched_time = request.scheduled_at or (now + timedelta(hours=4))
            title = request.followup_title or f"Admission Recovery Call: {lead.first_name}"
            task = FollowupTask(
                organisation_id=organisation_id,
                lead_id=lead.id,
                assigned_to_id=lead.assigned_to_id or user_id,
                created_by_id=user_id,
                title=title,
                task_type=request.followup_type or "Admission Recovery Call",
                scheduled_at=sched_time,
                priority="High",
                is_recovery=True,
            )
            db.add(task)
            await db.flush()
            action_desc = f"Scheduled recovery task: {title}"
            logged_activity = await act_service.log_activity(
                organisation_id=organisation_id,
                lead_id=lead.id,
                user_id=user_id,
                activity_type="recovery_task_scheduled",
                title="Recovery Follow-up Scheduled",
                description=action_desc,
                metadata_info={"task_id": str(task.id)},
            )

        elif request.action_type == "mark_contacted":
            lead.last_contacted_at = now
            if lead.status in ["New Enquiry", "Contact Pending"]:
                lead.status = "Contacted"
            action_desc = request.notes or "Contact successfully made by counsellor"
            logged_activity = await act_service.log_activity(
                organisation_id=organisation_id,
                lead_id=lead.id,
                user_id=user_id,
                activity_type="call_completed",
                title="Counsellor Contact Logged",
                description=action_desc,
            )

        elif request.action_type == "change_stage":
            if not request.new_stage:
                raise ValueError("new_stage is required for change_stage action")
            if request.new_stage in ["Lost", "Not Interested"] and not request.stage_reason:
                raise ValueError("A specific reason is mandatory when marking a lead as Lost or Not Interested")
            old_stage = lead.status
            lead.status = request.new_stage
            action_desc = f"Stage changed from '{old_stage}' → '{request.new_stage}'"
            if request.stage_reason:
                action_desc += f" (Reason: {request.stage_reason})"
            logged_activity = await act_service.log_activity(
                organisation_id=organisation_id,
                lead_id=lead.id,
                user_id=user_id,
                activity_type="stage_transition",
                title=f"Pipeline Stage: {request.new_stage}",
                description=action_desc,
                metadata_info={"from_stage": old_stage, "to_stage": request.new_stage, "reason": request.stage_reason},
            )

        elif request.action_type == "opt_out":
            lead.is_opted_out = True
            lead.opted_out_at = now
            lead.status = "Not Interested"
            action_desc = request.notes or "Student requested STOP / opt-out from communications"
            logged_activity = await act_service.log_activity(
                organisation_id=organisation_id,
                lead_id=lead.id,
                user_id=user_id,
                activity_type="opt_out_recorded",
                title="Student Opt-Out Recorded",
                description=action_desc,
            )

        elif request.action_type == "record_activity":
            action_desc = request.notes or "Interaction recorded"
            logged_activity = await act_service.log_activity(
                organisation_id=organisation_id,
                lead_id=lead.id,
                user_id=user_id,
                activity_type=request.activity_type or "note_added",
                title="Counsellor Note",
                description=action_desc,
            )
        else:
            raise ValueError(f"Unknown action_type: {request.action_type}")

        # Recalculate and persist recovery score and category
        score_detail = await RecoveryScoringService.recalculate_and_persist(db=db, lead=lead)

        await db.commit()

        return RecoveryActionResponse(
            success=True,
            message=f"Action '{request.action_type}' executed successfully.",
            lead_id=lead.id,
            updated_recovery_score=score_detail.recovery_score,
            updated_recovery_category=score_detail.recovery_category,
            activity_id=logged_activity.id if logged_activity else None,
        )

    @classmethod
    async def get_recovery_analytics(
        cls, db: AsyncSession, organisation_id: uuid.UUID
    ) -> RecoveryAnalyticsResponse:
        """Deep analytics on recovery distribution, course demand at risk, and resolution velocity."""
        overview = await cls.get_recovery_overview(db, organisation_id)

        # Category distribution
        categories = [
            {"category": "URGENT RECOVERY", "count": overview.urgent_recovery_count, "color": "#f43f5e"},
            {"category": "HIGH PRIORITY", "count": overview.high_priority_count, "color": "#8b5cf6"},
            {"category": "FOLLOW-UP DUE", "count": overview.followup_due_count, "color": "#f59e0b"},
            {"category": "RE-ENGAGEMENT", "count": overview.re_engagement_count, "color": "#f97316"},
            {"category": "APPLICATION RECOVERY", "count": overview.application_recovery_count, "color": "#06b6d4"},
            {"category": "COUNSELLING RECOVERY", "count": overview.counselling_recovery_count, "color": "#ec4899"},
            {"category": "HEALTHY PIPELINE", "count": overview.healthy_pipeline_count, "color": "#10b981"},
        ]

        # Course stats
        stmt_courses = (
            select(
                Lead.course_of_interest,
                func.count(Lead.id).label("total"),
                func.count(Lead.id).filter(Lead.recovery_category != "HEALTHY PIPELINE").label("at_risk"),
            )
            .where(and_(Lead.organisation_id == organisation_id, Lead.is_active == True))
            .group_by(Lead.course_of_interest)
            .order_by(func.count(Lead.id).desc())
        )
        c_res = await db.execute(stmt_courses)
        course_stats = [
            {
                "course": row[0] or "General Inquiries",
                "total_leads": row[1],
                "at_risk_leads": row[2],
            }
            for row in c_res.all()
        ]

        # Recovery conversion rate
        stmt_total_flagged = select(func.count(Lead.id)).where(
            and_(Lead.organisation_id == organisation_id, Lead.recovery_status.is_not(None))
        )
        flagged_res = await db.execute(stmt_total_flagged)
        total_flagged = flagged_res.scalar() or 0

        stmt_recovered = select(func.count(Lead.id)).where(
            and_(
                Lead.organisation_id == organisation_id,
                Lead.recovery_status.is_not(None),
                Lead.status.in_(["Contacted", "Interested", "Counselling Scheduled", "Admission Confirmed"]),
            )
        )
        rec_res = await db.execute(stmt_recovered)
        total_recovered = rec_res.scalar() or 0

        conv_rate = round((total_recovered / max(1, total_flagged)) * 100, 1) if total_flagged > 0 else 0.0

        return RecoveryAnalyticsResponse(
            category_distribution=categories,
            course_recovery_stats=course_stats,
            recovery_conversion_rate=conv_rate,
            total_at_risk=overview.total_at_risk,
            total_recovered=total_recovered,
            recovery_health_score=overview.recovery_health_score,
        )

    @classmethod
    async def get_lead_recommendation(
        cls, db: AsyncSession, organisation_id: uuid.UUID, lead_id: uuid.UUID
    ) -> RecoveryRecommendationResponse:
        """Derive actionable, factual admission recovery recommendation for a student."""
        stmt = (
            select(Lead)
            .where(and_(Lead.id == lead_id, Lead.organisation_id == organisation_id))
            .options(selectinload(Lead.assigned_to), selectinload(Lead.activities))
        )
        res = await db.execute(stmt)
        lead = res.scalar_one_or_none()
        if not lead:
            raise ValueError("Lead not found in organisation")

        # Load tasks
        t_stmt = (
            select(FollowupTask)
            .where(and_(FollowupTask.lead_id == lead.id, FollowupTask.organisation_id == organisation_id))
            .order_by(FollowupTask.scheduled_at.desc())
        )
        t_res = await db.execute(t_stmt)
        tasks = list(t_res.scalars().all())

        score_detail = RecoveryScoringService.evaluate_lead(lead, activities=lead.activities, tasks=tasks)
        full_name = f"{lead.first_name} {lead.last_name or ''}".strip()
        course_name = lead.course_of_interest or "the requested curriculum"

        if lead.is_opted_out:
            rec_text = f"Student {full_name} has explicitly opted out of communications. Do not perform recovery outreach."
        elif score_detail.recovery_category == "URGENT RECOVERY":
            rec_text = f"Call {full_name} today regarding {course_name}. Outstanding follow-up has lapsed and student is at high risk of dropping out."
        elif score_detail.recovery_category == "COUNSELLING RECOVERY":
            rec_text = f"Counselling session for {full_name} was missed or elapsed. Reach out to reschedule a 1-on-1 consultation."
        elif score_detail.recovery_category == "APPLICATION RECOVERY":
            rec_text = f"{full_name} started their application for {course_name} {score_detail.days_inactive} days ago. Contact them to help complete submission."
        elif score_detail.recovery_category == "FOLLOW-UP DUE":
            rec_text = f"Follow-up for {full_name} is overdue. Execute scheduled outreach."
        elif score_detail.recovery_category == "RE-ENGAGEMENT":
            rec_text = f"Re-engage {full_name} with course updates and batch details for {course_name}."
        else:
            rec_text = f"Maintain standard follow-up cycle for {full_name}."

        return RecoveryRecommendationResponse(
            lead_id=lead.id,
            student_name=full_name,
            recommended_action=score_detail.recommended_action,
            dynamic_recommendation=rec_text,
            recovery_category=score_detail.recovery_category,
            recovery_score=score_detail.recovery_score,
            is_eligible_for_outreach=score_detail.is_eligible_for_outreach,
            explanation=score_detail.explanation,
        )

    @classmethod
    async def generate_recovery_message(
        cls,
        db: AsyncSession,
        organisation_id: uuid.UUID,
        user_id: uuid.UUID,
        lead_id: uuid.UUID,
        request: RecoveryGenerateMessageRequest,
    ) -> RecoveryGenerateMessageResponse:
        """Generate human-reviewed, non-autonomous recovery outreach message across 9 admission scenarios."""
        # Load lead
        stmt = select(Lead).where(and_(Lead.id == lead_id, Lead.organisation_id == organisation_id))
        res = await db.execute(stmt)
        lead = res.scalar_one_or_none()
        if not lead:
            raise ValueError("Lead not found in organisation")

        # Opt-out constraint
        if lead.is_opted_out:
            raise ValueError("Cannot generate outreach message for student who has explicitly opted out of communications.")

        # Load organisation
        org_stmt = select(Organisation).where(Organisation.id == organisation_id)
        org_res = await db.execute(org_stmt)
        org = org_res.scalar_one()

        # Load user/counsellor
        user_stmt = select(User).where(User.id == user_id)
        user_res = await db.execute(user_stmt)
        user = user_res.scalar_one()

        # Scenario explanation dictionary
        scenario_reasons = {
            "initial_enquiry": "Student submitted an enquiry but has not had an introductory counseling consultation.",
            "course_info": "Engaged candidate requires detailed syllabus and curriculum highlights.",
            "fee_structure": "Candidate requested fee schedules or financing options.",
            "counselling_invitation": "Candidate requires personalized 1-on-1 counseling to confirm intent.",
            "missed_counselling": "Scheduled counseling session elapsed without student attendance.",
            "application_completion": "Candidate started application but documentation is pending submission.",
            "inactive_reengagement": "Candidate was previously active but has shown prolonged inactivity.",
            "deadline_reminder": "Admission cutoff or cohort registration deadline is approaching.",
            "scholarship_info": "Candidate is being evaluated for institutional merit scholarship eligibility.",
        }
        rec_reason = scenario_reasons.get(request.scenario, "Targeted admission recovery outreach.")

        # Build prompt
        full_name = f"{lead.first_name} {lead.last_name or ''}".strip()
        lang_label = "Tamil" if request.language == "ta" else ("Bilingual (English + Tamil)" if request.language == "bilingual" else "English")
        
        prompt = (
            f"You are an admissions counselor for an educational institution.\n"
            f"Generate a personalized, non-autonomous {request.channel.upper()} message in {lang_label}.\n"
            f"Student Name: {full_name or 'Student'}\n"
            f"Institute Name: {org.name}\n"
            f"Course: {lead.course_of_interest or 'our curriculum'}\n"
            f"Scenario: {request.scenario}\n"
            f"Pipeline Stage: {lead.status}\n"
            f"Counsellor Name: {user.full_name}\n"
        )
        if request.custom_instruction:
            prompt += f"Special Focus: {request.custom_instruction}\n"

        system_prompt = (
            "You are a professional educational counselor assistant for LeadPilot AI. "
            "Write polite, conversion-oriented, compliant messages without false guarantees or fabricated scholarships. "
            "Include an opt-out line at the end."
        )

        llm = get_llm_provider()
        llm_resp = await llm.generate(prompt=prompt, system_prompt=system_prompt)

        record = AIGeneration(
            id=uuid.uuid4(),
            organisation_id=organisation_id,
            lead_id=lead.id,
            user_id=user_id,
            prompt_template=request.scenario,
            language=request.language,
            channel=request.channel,
            generated_content=llm_resp.content,
            is_approved=False,
            provider=llm_resp.provider,
            model=llm_resp.model,
            tokens_used=llm_resp.tokens_used,
        )
        db.add(record)
        await db.flush()

        # Log activity
        act_service = ActivityService(db)
        await act_service.log_activity(
            organisation_id=organisation_id,
            lead_id=lead.id,
            user_id=user_id,
            activity_type="ai_recovery_message_generated",
            title=f"AI Recovery Message Drafted ({request.scenario})",
            description=f"Generated {lang_label} message for counsellor review: {rec_reason}",
            metadata_info={"generation_id": str(record.id), "scenario": request.scenario, "language": request.language},
        )

        await db.commit()

        return RecoveryGenerateMessageResponse(
            id=record.id,
            lead_id=lead.id,
            scenario=request.scenario,
            language=request.language,
            channel=request.channel,
            generated_content=record.generated_content,
            recommendation_reason=rec_reason,
            is_approved=record.is_approved,
            created_at=record.created_at or datetime.now(timezone.utc),
        )


