from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.dependencies import CurrentUser, get_current_user, get_db, require_role
from app.core.exceptions import (
    NotFoundError,
    TenantIsolationError,
    ValidationError,
)
from app.schemas.lead import LeadResponse
from app.schemas.pipeline import PipelineBoardResponse, StageTransitionRequest
from app.services.pipeline_service import PipelineService

router = APIRouter(prefix="/pipeline", tags=["pipeline"])


@router.post("/transition", response_model=LeadResponse)
async def transition_stage(
    body: StageTransitionRequest,
    current_user: Annotated[
        CurrentUser,
        Depends(require_role("super_admin", "owner", "admission_manager", "counsellor")),
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    svc = PipelineService(db)
    try:
        lead = await svc.transition_stage(
            organisation_id=uuid.UUID(current_user.organisation_id),
            user_id=uuid.UUID(current_user.id),
            user_role=current_user.role,
            request=body,
        )
        await db.commit()
        await db.refresh(lead)
        return lead
    except (ValidationError, NotFoundError, TenantIsolationError) as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.get("/board", response_model=PipelineBoardResponse)
async def get_pipeline_board(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    search: str | None = Query(None, description="Search by student name or phone"),
    priority: str | None = Query(None, description="Filter by priority: Hot, Warm, Cold"),
    assigned_to_id: uuid.UUID | None = Query(None, description="Filter by counsellor"),
):
    svc = PipelineService(db)
    return await svc.get_board(
        organisation_id=uuid.UUID(current_user.organisation_id),
        user_id=uuid.UUID(current_user.id),
        user_role=current_user.role,
        search=search,
        priority=priority,
        assigned_to_id=assigned_to_id,
    )
