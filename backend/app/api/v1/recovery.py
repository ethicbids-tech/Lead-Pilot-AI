from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.v1.dependencies import CurrentUser, get_current_user, get_db
from app.models.lead import Lead
from app.schemas.recovery import (
    CounsellingAwaitingItem,
    GenerateRecoveryTasksRequest,
    GenerateRecoveryTasksResponse,
    LeadScoreExplanation,
    MissedLeadItem,
    OverdueRecoveryItem,
    RecoverySummary,
    StalledLeadItem,
)
from app.services.lead_scoring_service import LeadScoringService
from app.services.recovery_service import RecoveryService

router = APIRouter(prefix="/recovery", tags=["Admission Recovery Intelligence"])


@router.get("/summary", response_model=RecoverySummary)
async def get_recovery_summary(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Get aggregated admission recovery metrics for executive dashboards."""
    return await RecoveryService.get_recovery_summary(
        db=db, organisation_id=uuid.UUID(current_user.organisation_id)
    )


@router.get("/missed-leads", response_model=list[MissedLeadItem])
async def get_missed_leads(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    hours: int = Query(24, ge=1, le=168, description="Hours threshold for uncontacted enquiries"),
):
    """Retrieve new enquiries that have received no counsellor contact past SLA threshold."""
    return await RecoveryService.get_missed_leads(
        db=db, organisation_id=uuid.UUID(current_user.organisation_id), hours=hours
    )


@router.get("/overdue-tasks", response_model=list[OverdueRecoveryItem])
async def get_overdue_tasks(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Retrieve all pending follow-up tasks that have passed their scheduled time."""
    return await RecoveryService.get_overdue_tasks(
        db=db, organisation_id=uuid.UUID(current_user.organisation_id)
    )


@router.get("/stalled-leads", response_model=list[StalledLeadItem])
async def get_stalled_leads(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = Query(7, ge=1, le=90, description="Days of inactivity threshold"),
):
    """Retrieve active pipeline leads suffering from prolonged inactivity."""
    return await RecoveryService.get_stalled_leads(
        db=db, organisation_id=uuid.UUID(current_user.organisation_id), days=days
    )


@router.get("/counselling-awaiting", response_model=list[CounsellingAwaitingItem])
async def get_counselling_awaiting(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Retrieve candidates scheduled for counseling whose appointment elapsed without confirmation."""
    return await RecoveryService.get_counselling_awaiting_recovery(
        db=db, organisation_id=uuid.UUID(current_user.organisation_id)
    )


@router.post("/generate-tasks", response_model=GenerateRecoveryTasksResponse)
async def generate_recovery_tasks(
    request: GenerateRecoveryTasksRequest,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Auto-generate recovery tasks and contextual bilingual reactivation copy for at-risk leads."""
    return await RecoveryService.generate_recovery_actions(
        db=db,
        organisation_id=uuid.UUID(current_user.organisation_id),
        user_id=uuid.UUID(current_user.id),
        request=request,
    )


@router.get("/scores/{lead_id}/explain", response_model=LeadScoreExplanation)
async def explain_lead_score(
    lead_id: uuid.UUID,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Retrieve transparent, rule-based lead scoring explanation and actionable conversion recommendations."""
    stmt = (
        select(Lead)
        .where(
            and_(
                Lead.id == lead_id,
                Lead.organisation_id == uuid.UUID(current_user.organisation_id),
            )
        )
        .options(selectinload(Lead.activities))
    )
    res = await db.execute(stmt)
    lead = res.scalar_one_or_none()
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")

    return LeadScoringService.calculate_score(lead, lead.activities)


@router.post("/scores/{lead_id}/recalculate", response_model=LeadScoreExplanation)
async def recalculate_lead_score(
    lead_id: uuid.UUID,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Recalculate and persist the lead score and priority based on updated interactions."""
    stmt = (
        select(Lead)
        .where(
            and_(
                Lead.id == lead_id,
                Lead.organisation_id == uuid.UUID(current_user.organisation_id),
            )
        )
        .options(selectinload(Lead.activities))
    )
    res = await db.execute(stmt)
    lead = res.scalar_one_or_none()
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")

    return await LeadScoringService.recalculate_and_update(db, lead, lead.activities)
