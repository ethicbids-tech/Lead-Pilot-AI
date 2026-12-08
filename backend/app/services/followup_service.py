from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    ConflictError,
    NotFoundError,
    TenantIsolationError,
    ValidationError,
)
from app.models.followup_task import FollowupTask
from app.models.lead import Lead
from app.models.membership import Membership
from app.schemas.followup import (
    FollowupCompleteRequest,
    FollowupRescheduleRequest,
    FollowupSummaryResponse,
    FollowupTaskCreate,
    FollowupTaskResponse,
    FollowupTaskUpdate,
)
from app.services.activity_service import ActivityService


class FollowupService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.activity_service = ActivityService(db)

    async def create_task(
        self,
        organisation_id: uuid.UUID,
        creator_user_id: uuid.UUID,
        data: FollowupTaskCreate,
    ) -> FollowupTask:
        # Verify lead belongs to organisation
        lead_res = await self.db.execute(
            select(Lead).where(
                Lead.id == data.lead_id,
                Lead.organisation_id == organisation_id,
                Lead.is_active == True,
            )
        )
        lead = lead_res.scalar_one_or_none()
        if not lead:
            raise NotFoundError("Lead not found or does not belong to your organisation")

        assigned_id = data.assigned_to_id or lead.assigned_to_id or creator_user_id
        if assigned_id:
            await self._verify_membership(organisation_id, assigned_id)

        task = FollowupTask(
            id=uuid.uuid4(),
            organisation_id=organisation_id,
            lead_id=data.lead_id,
            assigned_to_id=assigned_id,
            created_by_id=creator_user_id,
            title=data.title,
            task_type=data.task_type,
            scheduled_at=data.scheduled_at,
            priority=data.priority,
            status="Pending",
        )
        self.db.add(task)
        await self.db.flush()

        # Log activity on lead timeline
        await self.activity_service.log_activity(
            organisation_id=organisation_id,
            lead_id=data.lead_id,
            activity_type="followup_scheduled",
            title=f"Follow-up scheduled: {task.title}",
            description=f"Type: {task.task_type} · Scheduled for {task.scheduled_at.strftime('%Y-%m-%d %H:%M UTC')}",
            user_id=creator_user_id,
        )

        return task

    async def get_task(
        self,
        task_id: uuid.UUID,
        organisation_id: uuid.UUID,
        user_id: uuid.UUID,
        user_role: str,
    ) -> FollowupTask:
        res = await self.db.execute(
            select(FollowupTask).where(FollowupTask.id == task_id)
        )
        task = res.scalar_one_or_none()
        if not task:
            raise NotFoundError("Follow-up task not found")

        if task.organisation_id != organisation_id:
            raise TenantIsolationError("Access denied: Task belongs to another organisation")

        if user_role == "counsellor" and task.assigned_to_id != user_id:
            raise TenantIsolationError("Counsellor can only access assigned tasks")

        return task

    async def list_tasks(
        self,
        organisation_id: uuid.UUID,
        user_id: uuid.UUID,
        user_role: str,
        lead_id: uuid.UUID | None = None,
        filter_type: str | None = None,  # "all", "pending", "overdue", "today", "completed", "escalated"
        assigned_to_id: uuid.UUID | None = None,
        page: int = 1,
        page_size: int = 25,
    ) -> tuple[list[FollowupTaskResponse], int]:
        filters = [FollowupTask.organisation_id == organisation_id]

        if user_role == "counsellor":
            filters.append(FollowupTask.assigned_to_id == user_id)
        elif assigned_to_id:
            filters.append(FollowupTask.assigned_to_id == assigned_to_id)

        if lead_id:
            filters.append(FollowupTask.lead_id == lead_id)

        now = datetime.now(timezone.utc)
        today_start = datetime(now.year, now.month, now.day, tzinfo=timezone.utc)
        today_end = today_start + timedelta(days=1)

        if filter_type == "pending":
            filters.append(FollowupTask.status == "Pending")
        elif filter_type == "overdue":
            filters.append(
                and_(FollowupTask.status == "Pending", FollowupTask.scheduled_at < now)
            )
        elif filter_type == "today":
            filters.append(
                and_(
                    FollowupTask.scheduled_at >= today_start,
                    FollowupTask.scheduled_at < today_end,
                )
            )
        elif filter_type == "completed":
            filters.append(FollowupTask.status == "Completed")
        elif filter_type == "escalated":
            filters.append(FollowupTask.is_escalated == True)

        count_q = select(func.count(FollowupTask.id)).where(and_(*filters))
        total_res = await self.db.execute(count_q)
        total = total_res.scalar_one() or 0

        offset = (page - 1) * page_size
        items_q = (
            select(FollowupTask)
            .where(and_(*filters))
            .order_by(FollowupTask.scheduled_at.asc())
            .offset(offset)
            .limit(page_size)
        )
        items_res = await self.db.execute(items_q)
        tasks = items_res.scalars().all()

        results = []
        for t in tasks:
            resp = FollowupTaskResponse.model_validate(t)
            # Compute is_overdue dynamically
            scheduled = t.scheduled_at
            if scheduled.tzinfo is None:
                scheduled = scheduled.replace(tzinfo=timezone.utc)
            resp.is_overdue = t.status == "Pending" and scheduled < now
            results.append(resp)

        return results, total

    async def complete_task(
        self,
        task_id: uuid.UUID,
        organisation_id: uuid.UUID,
        user_id: uuid.UUID,
        user_role: str,
        data: FollowupCompleteRequest,
    ) -> FollowupTask:
        task = await self.get_task(task_id, organisation_id, user_id, user_role)

        if task.status == "Completed":
            raise ConflictError("Task is already marked as completed")

        now = datetime.now(timezone.utc)
        task.status = "Completed"
        task.completed_at = now
        task.completed_by_id = user_id
        task.outcome_notes = data.outcome_notes

        # Log activity on lead timeline
        await self.activity_service.log_activity(
            organisation_id=organisation_id,
            lead_id=task.lead_id,
            activity_type="followup_completed",
            title=f"Follow-up completed: {task.title}",
            description=f"Outcome: {data.outcome_notes}",
            user_id=user_id,
            metadata_info={"task_id": str(task.id), "task_type": task.task_type},
        )

        # Update lead stage if requested
        if data.new_stage:
            lead_res = await self.db.execute(select(Lead).where(Lead.id == task.lead_id))
            lead = lead_res.scalar_one()
            old_stage = lead.status
            lead.status = data.new_stage

            await self.activity_service.log_activity(
                organisation_id=organisation_id,
                lead_id=lead.id,
                activity_type="stage_transition",
                title=f"Pipeline Stage: {data.new_stage}",
                description=f"Progressed from '{old_stage}' to '{data.new_stage}' after follow-up",
                user_id=user_id,
            )

        return task

    async def reschedule_task(
        self,
        task_id: uuid.UUID,
        organisation_id: uuid.UUID,
        user_id: uuid.UUID,
        user_role: str,
        data: FollowupRescheduleRequest,
    ) -> FollowupTask:
        task = await self.get_task(task_id, organisation_id, user_id, user_role)

        if task.status == "Completed":
            raise ConflictError("Cannot reschedule an already completed task")

        old_scheduled = task.scheduled_at
        task.status = "Pending"
        task.scheduled_at = data.new_scheduled_at
        task.reschedule_count += 1

        # Check escalation threshold: 2 or more reschedules
        if task.reschedule_count >= 2 and not task.is_escalated:
            task.is_escalated = True
            task.escalated_at = datetime.now(timezone.utc)
            task.escalation_reason = (
                f"Rescheduled {task.reschedule_count} times. Last reason: {data.reason}"
            )

        await self.activity_service.log_activity(
            organisation_id=organisation_id,
            lead_id=task.lead_id,
            activity_type="followup_rescheduled",
            title=f"Follow-up rescheduled (Count: {task.reschedule_count})",
            description=f"Moved from {old_scheduled.strftime('%Y-%m-%d')} to {data.new_scheduled_at.strftime('%Y-%m-%d')} · Reason: {data.reason}",
            user_id=user_id,
            metadata_info={
                "task_id": str(task.id),
                "reschedule_count": task.reschedule_count,
                "is_escalated": task.is_escalated,
            },
        )

        return task

    async def run_overdue_check_and_escalate(
        self, organisation_id: uuid.UUID
    ) -> dict[str, int]:
        """Scan pending tasks for overdue status and escalate those overdue > 24 hours."""
        now = datetime.now(timezone.utc)
        threshold_24h = now - timedelta(hours=24)

        query = select(FollowupTask).where(
            FollowupTask.organisation_id == organisation_id,
            FollowupTask.status == "Pending",
            FollowupTask.scheduled_at < threshold_24h,
            FollowupTask.is_escalated == False,
        )
        res = await self.db.execute(query)
        stale_tasks = res.scalars().all()

        escalated_count = 0
        for task in stale_tasks:
            task.is_escalated = True
            task.escalated_at = now
            task.escalation_reason = "Overdue by more than 24 hours without action"
            escalated_count += 1

            await self.activity_service.log_activity(
                organisation_id=organisation_id,
                lead_id=task.lead_id,
                activity_type="task_escalated",
                title=f"Overdue Task Escalated: {task.title}",
                description="Task overdue by over 24 hours. Manager attention requested.",
                metadata_info={"task_id": str(task.id)},
            )

        from app.services.notification_service import NotificationService

        await NotificationService(self.db).sync_followup_notifications(organisation_id)
        return {"escalated_count": escalated_count}

    async def get_summary(
        self,
        organisation_id: uuid.UUID,
        user_id: uuid.UUID,
        user_role: str,
    ) -> FollowupSummaryResponse:
        now = datetime.now(timezone.utc)
        today_start = datetime(now.year, now.month, now.day, tzinfo=timezone.utc)
        today_end = today_start + timedelta(days=1)

        base_filter = [FollowupTask.organisation_id == organisation_id]
        if user_role == "counsellor":
            base_filter.append(FollowupTask.assigned_to_id == user_id)

        # Pending count
        p_res = await self.db.execute(
            select(func.count(FollowupTask.id)).where(
                *base_filter, FollowupTask.status == "Pending"
            )
        )
        pending = p_res.scalar_one() or 0

        # Overdue count
        o_res = await self.db.execute(
            select(func.count(FollowupTask.id)).where(
                *base_filter,
                FollowupTask.status == "Pending",
                FollowupTask.scheduled_at < now,
            )
        )
        overdue = o_res.scalar_one() or 0

        # Due today count
        d_res = await self.db.execute(
            select(func.count(FollowupTask.id)).where(
                *base_filter,
                FollowupTask.status == "Pending",
                FollowupTask.scheduled_at >= today_start,
                FollowupTask.scheduled_at < today_end,
            )
        )
        due_today = d_res.scalar_one() or 0

        # Completed today count
        c_res = await self.db.execute(
            select(func.count(FollowupTask.id)).where(
                *base_filter,
                FollowupTask.status == "Completed",
                FollowupTask.completed_at >= today_start,
                FollowupTask.completed_at < today_end,
            )
        )
        completed_today = c_res.scalar_one() or 0

        # Escalated count
        e_res = await self.db.execute(
            select(func.count(FollowupTask.id)).where(
                *base_filter,
                FollowupTask.status == "Pending",
                FollowupTask.is_escalated == True,
            )
        )
        escalated = e_res.scalar_one() or 0

        return FollowupSummaryResponse(
            pending_count=pending,
            overdue_count=overdue,
            due_today_count=due_today,
            completed_today_count=completed_today,
            escalated_count=escalated,
        )

    async def _verify_membership(
        self, organisation_id: uuid.UUID, user_id: uuid.UUID
    ) -> Membership:
        res = await self.db.execute(
            select(Membership).where(
                Membership.organisation_id == organisation_id,
                Membership.user_id == user_id,
                Membership.is_active == True,
            )
        )
        member = res.scalar_one_or_none()
        if not member:
            raise ValidationError("Assigned user is not an active member of this organisation")
        return member
