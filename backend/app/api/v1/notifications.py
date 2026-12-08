from __future__ import annotations

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.dependencies import CurrentUser, get_current_user, get_db
from app.core.exceptions import NotFoundError
from app.services.notification_service import NotificationService

router = APIRouter(prefix="/notifications", tags=["notifications"])


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organisation_id: UUID
    user_id: UUID
    notification_type: str
    title: str
    message: str
    resource_type: str | None = None
    resource_id: UUID | None = None
    is_read: bool
    read_at: datetime | None = None
    created_at: datetime


class NotificationListResponse(BaseModel):
    items: list[NotificationResponse]
    unread_count: int


class NotificationPreferencesRequest(BaseModel):
    followup_reminder: bool | None = None
    overdue_task: bool | None = None
    escalation: bool | None = None
    invitation: bool | None = None


@router.get("", response_model=NotificationListResponse)
async def list_notifications(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    unread_only: bool = Query(False),
    limit: int = Query(30, ge=1, le=100),
):
    svc = NotificationService(db)
    items, unread_count = await svc.list_notifications(
        organisation_id=current_user.organisation_id,
        user_id=current_user.id,
        unread_only=unread_only,
        limit=limit,
    )
    return NotificationListResponse(
        items=[NotificationResponse.model_validate(i) for i in items],
        unread_count=unread_count,
    )


@router.post("/sync", status_code=status.HTTP_200_OK)
async def sync_notifications(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    svc = NotificationService(db)
    processed = await svc.sync_followup_notifications(current_user.organisation_id)
    await db.commit()
    return {"processed": processed}


@router.post("/read-all", status_code=status.HTTP_200_OK)
async def mark_all_read(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    svc = NotificationService(db)
    updated = await svc.mark_all_read(current_user.organisation_id, current_user.id)
    await db.commit()
    return {"updated": updated}


@router.post("/{notification_id}/read", response_model=NotificationResponse)
async def mark_notification_read(
    notification_id: UUID,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    svc = NotificationService(db)
    try:
        notif = await svc.mark_read(
            organisation_id=current_user.organisation_id,
            user_id=current_user.id,
            notification_id=notification_id,
        )
        await db.commit()
        return NotificationResponse.model_validate(notif)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=e.detail)


@router.get("/preferences", response_model=dict[str, bool])
async def get_notification_preferences(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    svc = NotificationService(db)
    return await svc.get_preferences(current_user.id)


@router.patch("/preferences", response_model=dict[str, bool])
async def update_notification_preferences(
    body: NotificationPreferencesRequest,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    svc = NotificationService(db)
    updates = body.model_dump(exclude_none=True)
    prefs = await svc.update_preferences(current_user.id, updates)
    await db.commit()
    return prefs
