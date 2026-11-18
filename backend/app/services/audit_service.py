from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog


class AuditService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def log(
        self,
        organisation_id: str | uuid.UUID,
        action: str,
        resource_type: str,
        user_id: str | uuid.UUID | None = None,
        resource_id: str | uuid.UUID | None = None,
        before_state: dict | None = None,
        after_state: dict | None = None,
        ip_address: str | None = None,
    ) -> AuditLog:
        entry = AuditLog(
            id=uuid.uuid4(),
            organisation_id=uuid.UUID(str(organisation_id)),
            user_id=uuid.UUID(str(user_id)) if user_id else None,
            action=action,
            resource_type=resource_type,
            resource_id=uuid.UUID(str(resource_id)) if resource_id else None,
            before_state=before_state,
            after_state=after_state,
            ip_address=ip_address,
        )
        self.db.add(entry)
        await self.db.flush()
        return entry
