from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.activity import Activity


class ActivityService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def log_activity(
        self,
        organisation_id: uuid.UUID,
        lead_id: uuid.UUID,
        activity_type: str,
        title: str,
        description: str | None = None,
        user_id: uuid.UUID | None = None,
        metadata_info: dict[str, Any] | None = None,
    ) -> Activity:
        activity = Activity(
            id=uuid.uuid4(),
            organisation_id=organisation_id,
            lead_id=lead_id,
            user_id=user_id,
            activity_type=activity_type,
            title=title,
            description=description,
            metadata_info=metadata_info,
        )
        self.db.add(activity)
        return activity
