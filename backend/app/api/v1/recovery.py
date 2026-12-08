from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.v1.dependencies import CurrentUser, get_current_user, get_db, require_role
from app.models.lead import Lead
from app.schemas.recovery import (
    CounsellingAwaitingItem,
    GenerateRecoveryTasksRequest,
    GenerateRecoveryTasksResponse,
    LeadScoreExplanation,
    MissedLeadItem,
    OverdueRecoveryItem,
    RecoveryActionRequest,
    RecoveryActionResponse,
    RecoveryAnalyticsResponse,
    RecoveryGenerateMessageRequest,
    RecoveryGenerateMessageResponse,
    RecoveryLeadDetail,
    RecoveryOverview,
    RecoveryQueueResponse,
    RecoveryRecommendationResponse,
    RecoverySummary,
    StalledLeadItem,
)
from app.services.lead_scoring_service import LeadScoringService
from app.services.recovery_service import RecoveryService

router = APIRouter(prefix="/recovery", tags=["Admission Recovery Intelligence"])


# ============================================================================
# Phase 2 Endpoints
# ============================================================================

@router.get("/overview", response_model=RecoveryOverview)
async def get_recovery_overview(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Retrieve multi-category admission recovery overview metrics and pipeline health score."""
    return await RecoveryService.get_recovery_overview(
        db=db, organisation_id=uuid.UUID(current_user.organisation_id)
    )


@router.get("/queue", response_model=RecoveryQueueResponse)
async def get_recovery_queue(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    category: str | None = Query(None, description="Filter by recovery category"),
    course: str | None = Query(None, description="Filter by course name"),
    counsellor_id: uuid.UUID | None = Query(None, description="Filter by assigned counsellor"),
    source: str | None = Query(None, description="Filter by acquisition source"),
    min_score: int | None = Query(None, ge=0, le=100, description="Minimum recovery score"),
    max_score: int | None = Query(None, ge=0, le=100, description="Maximum recovery score"),
    search: str | None = Query(None, description="Search student name, phone, or email"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    sort_by: str = Query("recovery_score", description="Sort field: recovery_score, last_contacted_at, created_at"),
    sort_order: str = Query("desc", description="Sort order: asc or desc"),
):
    """Retrieve unified, filterable, and sortable admission recovery queue."""
    return await RecoveryService.get_recovery_queue(
        db=db,
        organisation_id=uuid.UUID(current_user.organisation_id),
        category=category,
        course=course,
        counsellor_id=counsellor_id,
        source=source,
        min_score=min_score,
        max_score=max_score,
        search=search,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get("/leads/{lead_id}", response_model=RecoveryLeadDetail)
async def get_recovery_lead_detail(
    lead_id: uuid.UUID,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Retrieve comprehensive recovery dossier, score breakdown, and dynamic recommendation for a lead."""
    try:
        return await RecoveryService.get_recovery_lead_detail(
            db=db,
            organisation_id=uuid.UUID(current_user.organisation_id),
            lead_id=lead_id,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get("/analytics", response_model=RecoveryAnalyticsResponse)
async def get_recovery_analytics(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Retrieve admission recovery analytics: category distribution, at-risk courses, and resolution velocity."""
    return await RecoveryService.get_recovery_analytics(
        db=db, organisation_id=uuid.UUID(current_user.organisation_id)
    )


@router.post("/leads/{lead_id}/recommendation", response_model=RecoveryRecommendationResponse)
async def get_recovery_recommendation(
    lead_id: uuid.UUID,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Derive dynamic, factual recovery recommendation grounded strictly in lead timeline data."""
    try:
        return await RecoveryService.get_lead_recommendation(
            db=db,
            organisation_id=uuid.UUID(current_user.organisation_id),
            lead_id=lead_id,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post("/leads/{lead_id}/actions", response_model=RecoveryActionResponse)
async def execute_recovery_action(
    lead_id: uuid.UUID,
    request: RecoveryActionRequest,
    current_user: Annotated[
        CurrentUser,
        Depends(require_role("super_admin", "owner", "admission_manager", "counsellor")),
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Execute direct counsellor recovery actions: assign, schedule follow-up, mark contacted, change stage, opt out."""
    try:
        return await RecoveryService.execute_recovery_action(
            db=db,
            organisation_id=uuid.UUID(current_user.organisation_id),
            user_id=uuid.UUID(current_user.id),
            lead_id=lead_id,
            request=request,
        )
    except ValueError as e:
        status_code = status.HTTP_404_NOT_FOUND if "not found" in str(e).lower() else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=status_code, detail=str(e))


@router.post("/leads/{lead_id}/generate-message", response_model=RecoveryGenerateMessageResponse, status_code=status.HTTP_201_CREATED)
async def generate_recovery_message(
    lead_id: uuid.UUID,
    request: RecoveryGenerateMessageRequest,
    current_user: Annotated[
        CurrentUser,
        Depends(require_role("super_admin", "owner", "admission_manager", "counsellor")),
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Generate human-in-the-loop contextual recovery outreach copy across 9 admission scenarios with English/Tamil support."""
    try:
        return await RecoveryService.generate_recovery_message(
            db=db,
            organisation_id=uuid.UUID(current_user.organisation_id),
            user_id=uuid.UUID(current_user.id),
            lead_id=lead_id,
            request=request,
        )
    except ValueError as e:
        status_code = status.HTTP_404_NOT_FOUND if "not found" in str(e).lower() else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=status_code, detail=str(e))


# ============================================================================
# Phase 1 & Legacy Compatibility Endpoints
# ============================================================================

@router.get("/summary", response_model=RecoverySummary)
async def get_recovery_summary(
    current_user: Annotated[CurrentUser , Depends(get_current_user)],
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
