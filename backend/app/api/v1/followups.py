from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.dependencies import CurrentUser, get_current_user, get_db, require_role
from app.core.exceptions import (
    ConflictError,
    NotFoundError,
    TenantIsolationError,
    ValidationError,
)
from app.schemas.followup import (
    FollowupCompleteRequest,
    FollowupRescheduleRequest,
    FollowupSummaryResponse,
    FollowupTaskCreate,
    FollowupTaskResponse,
    FollowupTaskUpdate,
)
from app.services.followup_service import FollowupService

router = APIRouter(prefix="/followups", tags=["followups"])


@router.post("", response_model=FollowupTaskResponse, status_code=status.HTTP_201_CREATED)
async def create_followup_task(
    body: FollowupTaskCreate,
    current_user: Annotated[
        CurrentUser,
        Depends(require_role("super_admin", "owner", "admission_manager", "counsellor")),
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    svc = FollowupService(db)
    try:
        task = await svc.create_task(
            organisation_id=uuid.UUID(current_user.organisation_id),
            creator_user_id=uuid.UUID(current_user.id),
            data=body,
        )
        await db.commit()
        await db.refresh(task)
        return task
    except (NotFoundError, ValidationError, TenantIsolationError) as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.get("", response_model=list[FollowupTaskResponse])
async def list_followup_tasks(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    lead_id: uuid.UUID | None = Query(None, description="Filter by lead ID"),
    filter_type: str | None = Query(
        None,
        description="Filter by type: pending, overdue, today, completed, escalated",
    ),
    assigned_to_id: uuid.UUID | None = Query(None, description="Filter by counsellor"),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
):
    svc = FollowupService(db)
    tasks, _ = await svc.list_tasks(
        organisation_id=uuid.UUID(current_user.organisation_id),
        user_id=uuid.UUID(current_user.id),
        user_role=current_user.role,
        lead_id=lead_id,
        filter_type=filter_type,
        assigned_to_id=assigned_to_id,
        page=page,
        page_size=page_size,
    )
    return tasks


@router.get("/summary", response_model=FollowupSummaryResponse)
async def get_followup_summary(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    svc = FollowupService(db)
    return await svc.get_summary(
        organisation_id=uuid.UUID(current_user.organisation_id),
        user_id=uuid.UUID(current_user.id),
        user_role=current_user.role,
    )


@router.get("/{task_id}", response_model=FollowupTaskResponse)
async def get_followup_task(
    task_id: uuid.UUID,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    svc = FollowupService(db)
    try:
        task = await svc.get_task(
            task_id=task_id,
            organisation_id=uuid.UUID(current_user.organisation_id),
            user_id=uuid.UUID(current_user.id),
            user_role=current_user.role,
        )
        return task
    except (NotFoundError, TenantIsolationError) as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.post("/{task_id}/complete", response_model=FollowupTaskResponse)
async def complete_followup_task(
    task_id: uuid.UUID,
    body: FollowupCompleteRequest,
    current_user: Annotated[
        CurrentUser,
        Depends(require_role("super_admin", "owner", "admission_manager", "counsellor")),
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    svc = FollowupService(db)
    try:
        task = await svc.complete_task(
            task_id=task_id,
            organisation_id=uuid.UUID(current_user.organisation_id),
            user_id=uuid.UUID(current_user.id),
            user_role=current_user.role,
            data=body,
        )
        await db.commit()
        await db.refresh(task)
        return task
    except (NotFoundError, ConflictError, TenantIsolationError, ValidationError) as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.post("/{task_id}/reschedule", response_model=FollowupTaskResponse)
async def reschedule_followup_task(
    task_id: uuid.UUID,
    body: FollowupRescheduleRequest,
    current_user: Annotated[
        CurrentUser,
        Depends(require_role("super_admin", "owner", "admission_manager", "counsellor")),
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    svc = FollowupService(db)
    try:
        task = await svc.reschedule_task(
            task_id=task_id,
            organisation_id=uuid.UUID(current_user.organisation_id),
            user_id=uuid.UUID(current_user.id),
            user_role=current_user.role,
            data=body,
        )
        await db.commit()
        await db.refresh(task)
        return task
    except (NotFoundError, ConflictError, TenantIsolationError, ValidationError) as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.post("/run-overdue-check")
async def trigger_overdue_check(
    current_user: Annotated[
        CurrentUser,
        Depends(require_role("super_admin", "owner", "admission_manager")),
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    svc = FollowupService(db)
    result = await svc.run_overdue_check_and_escalate(
        organisation_id=uuid.UUID(current_user.organisation_id)
    )
    await db.commit()
    return result
