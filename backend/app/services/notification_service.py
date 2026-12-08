from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.followup_task import FollowupTask
from app.models.membership import Membership
from app.models.notification import Notification
from app.models.user import User

DEFAULT_NOTIFICATION_PREFS: dict[str, bool] = {
    "followup_reminder": True,
    "overdue_task": True,
    "escalation": True,
    "invitation": True,
}


class NotificationService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_preferences(self, user_id: str | uuid.UUID) -> dict[str, bool]:
        res = await self.db.execute(select(User).where(User.id == uuid.UUID(str(user_id))))
        user = res.scalar_one_or_none()
        prefs = dict(DEFAULT_NOTIFICATION_PREFS)
        if user and isinstance(user.notification_preferences, dict):
            for k, v in user.notification_preferences.items():
                if k in prefs and isinstance(v, bool):
                    prefs[k] = v
        return prefs

    async def update_preferences(
        self, user_id: str | uuid.UUID, updates: dict[str, bool]
    ) -> dict[str, bool]:
        res = await self.db.execute(select(User).where(User.id == uuid.UUID(str(user_id))))
        user = res.scalar_one_or_none()
        if not user:
            raise NotFoundError("User not found")
        prefs = await self.get_preferences(user_id)
        for k, v in updates.items():
            if k in DEFAULT_NOTIFICATION_PREFS and isinstance(v, bool):
                prefs[k] = v
        user.notification_preferences = prefs
        await self.db.flush()
        return prefs

    async def create_notification(
        self,
        organisation_id: str | uuid.UUID,
        user_id: str | uuid.UUID,
        notification_type: str,
        title: str,
        message: str,
        dedupe_key: str | None = None,
        resource_type: str | None = None,
        resource_id: str | uuid.UUID | None = None,
        scheduled_for: datetime | None = None,
    ) -> Notification | None:
        org_uuid = uuid.UUID(str(organisation_id))
        user_uuid = uuid.UUID(str(user_id))

        prefs = await self.get_preferences(user_uuid)
        if not prefs.get(notification_type, True):
            return None

        if dedupe_key:
            existing_res = await self.db.execute(
                select(Notification).where(
                    Notification.organisation_id == org_uuid,
                    Notification.user_id == user_uuid,
                    Notification.dedupe_key == dedupe_key,
                )
            )
            existing = existing_res.scalar_one_or_none()
            if existing:
                return existing

        now = datetime.now(timezone.utc)
        notif = Notification(
            id=uuid.uuid4(),
            organisation_id=org_uuid,
            user_id=user_uuid,
            notification_type=notification_type,
            title=title[:255],
            message=message,
            dedupe_key=dedupe_key,
            resource_type=resource_type,
            resource_id=uuid.UUID(str(resource_id)) if resource_id else None,
            scheduled_for=scheduled_for,
            delivered_at=now,
        )
        self.db.add(notif)
        await self.db.flush()
        return notif

    async def list_notifications(
        self,
        organisation_id: str | uuid.UUID,
        user_id: str | uuid.UUID,
        unread_only: bool = False,
        limit: int = 30,
    ) -> tuple[list[Notification], int]:
        org_uuid = uuid.UUID(str(organisation_id))
        user_uuid = uuid.UUID(str(user_id))

        query = select(Notification).where(
            Notification.organisation_id == org_uuid,
            Notification.user_id == user_uuid,
        )
        if unread_only:
            query = query.where(Notification.is_read == False)
        query = query.order_by(Notification.created_at.desc()).limit(limit)

        items_res = await self.db.execute(query)
        items = list(items_res.scalars().all())

        unread_res = await self.db.execute(
            select(func.count(Notification.id)).where(
                Notification.organisation_id == org_uuid,
                Notification.user_id == user_uuid,
                Notification.is_read == False,
            )
        )
        unread_count = int(unread_res.scalar_one() or 0)
        return items, unread_count

    async def mark_read(
        self,
        organisation_id: str | uuid.UUID,
        user_id: str | uuid.UUID,
        notification_id: str | uuid.UUID,
    ) -> Notification:
        res = await self.db.execute(
            select(Notification).where(
                Notification.id == uuid.UUID(str(notification_id)),
                Notification.organisation_id == uuid.UUID(str(organisation_id)),
                Notification.user_id == uuid.UUID(str(user_id)),
            )
        )
        notif = res.scalar_one_or_none()
        if not notif:
            raise NotFoundError("Notification not found")
        if not notif.is_read:
            notif.is_read = True
            notif.read_at = datetime.now(timezone.utc)
            await self.db.flush()
        return notif

    async def mark_all_read(
        self,
        organisation_id: str | uuid.UUID,
        user_id: str | uuid.UUID,
    ) -> int:
        now = datetime.now(timezone.utc)
        res = await self.db.execute(
            update(Notification)
            .where(
                Notification.organisation_id == uuid.UUID(str(organisation_id)),
                Notification.user_id == uuid.UUID(str(user_id)),
                Notification.is_read == False,
            )
            .values(is_read=True, read_at=now)
        )
        await self.db.flush()
        return int(res.rowcount or 0)

    async def sync_followup_notifications(
        self, organisation_id: str | uuid.UUID
    ) -> int:
        """
        Database-backed scheduled/on-demand notification generator.
        Generates deduplicated notifications for upcoming reminders, overdue tasks,
        and escalated follow-up tasks.
        """
        org_uuid = uuid.UUID(str(organisation_id))
        now = datetime.now(timezone.utc)
        upcoming_cutoff = now + timedelta(hours=24)

        # Find active owners & admission_managers as fallback / escalation recipients
        mgr_res = await self.db.execute(
            select(Membership.user_id).where(
                Membership.organisation_id == org_uuid,
                Membership.is_active == True,
                Membership.role.in_(("owner", "admission_manager")),
            )
        )
        manager_ids = [row[0] for row in mgr_res.all()]

        tasks_res = await self.db.execute(
            select(FollowupTask).where(
                FollowupTask.organisation_id == org_uuid,
                FollowupTask.status == "Pending",
                FollowupTask.scheduled_at <= upcoming_cutoff,
            )
        )
        tasks = list(tasks_res.scalars().all())

        created = 0
        for task in tasks:
            sched = task.scheduled_at
            if sched.tzinfo is None:
                sched = sched.replace(tzinfo=timezone.utc)

            assignee_id = task.assigned_to_id or (manager_ids[0] if manager_ids else None)
            if not assignee_id:
                continue

            if task.is_escalated:
                for mgr_id in manager_ids or [assignee_id]:
                    n = await self.create_notification(
                        organisation_id=org_uuid,
                        user_id=mgr_id,
                        notification_type="escalation",
                        title=f"Escalated Follow-up: {task.title}",
                        message="Follow-up task is overdue by more than 24 hours and requires attention.",
                        dedupe_key=f"escalation:{task.id}",
                        resource_type="followup_task",
                        resource_id=task.id,
                        scheduled_for=sched,
                    )
                    if n:
                        created += 1
            elif sched < now:
                n = await self.create_notification(
                    organisation_id=org_uuid,
                    user_id=assignee_id,
                    notification_type="overdue_task",
                    title=f"Overdue Follow-up: {task.title}",
                    message=f"Scheduled {task.task_type} is now overdue.",
                    dedupe_key=f"overdue:{task.id}",
                    resource_type="followup_task",
                    resource_id=task.id,
                    scheduled_for=sched,
                )
                if n:
                    created += 1
            else:
                n = await self.create_notification(
                    organisation_id=org_uuid,
                    user_id=assignee_id,
                    notification_type="followup_reminder",
                    title=f"Upcoming Follow-up: {task.title}",
                    message=f"{task.task_type} is due within 24 hours.",
                    dedupe_key=f"reminder:{task.id}",
                    resource_type="followup_task",
                    resource_id=task.id,
                    scheduled_for=sched,
                )
                if n:
                    created += 1

        return created
