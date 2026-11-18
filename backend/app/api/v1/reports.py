from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.dependencies import CurrentUser, get_current_user, get_db
from app.schemas.reporting import (
    AdmissionFunnelReport,
    CounsellorScorecard,
    CourseMetric,
    DropReasonMetric,
    ExecutiveAdmissionReport,
    RecoveryImpactReport,
    SourceMetric,
)
from app.services.reporting_service import ReportingService

router = APIRouter(prefix="/reports", tags=["Admission Analytics & Counsellor Intelligence"])


@router.get("/executive", response_model=ExecutiveAdmissionReport)
async def get_executive_report(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Retrieve comprehensive executive admissions intelligence report."""
    return await ReportingService.get_executive_report(
        db=db, organisation_id=uuid.UUID(current_user.organisation_id)
    )


@router.get("/funnel", response_model=AdmissionFunnelReport)
async def get_admission_funnel(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Retrieve funnel stage counts and drop-off conversion rates."""
    return await ReportingService.get_funnel_metrics(
        db=db, organisation_id=uuid.UUID(current_user.organisation_id)
    )


@router.get("/sources", response_model=list[SourceMetric])
async def get_source_metrics(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Retrieve lead volume and admission conversion rate by marketing source."""
    return await ReportingService.get_source_metrics(
        db=db, organisation_id=uuid.UUID(current_user.organisation_id)
    )


@router.get("/courses", response_model=list[CourseMetric])
async def get_course_metrics(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Retrieve program-wise student enquiry demand and conversion rates."""
    return await ReportingService.get_course_metrics(
        db=db, organisation_id=uuid.UUID(current_user.organisation_id)
    )


@router.get("/counsellors", response_model=list[CounsellorScorecard])
async def get_counsellor_scorecards(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Retrieve counsellor performance intelligence, SLA adherence, and conversion league table."""
    return await ReportingService.get_counsellor_scorecards(
        db=db, organisation_id=uuid.UUID(current_user.organisation_id)
    )


@router.get("/drop-reasons", response_model=list[DropReasonMetric])
async def get_drop_reasons(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Retrieve lost reason analysis for dropped prospects."""
    return await ReportingService.get_drop_reasons(
        db=db, organisation_id=uuid.UUID(current_user.organisation_id)
    )


@router.get("/recovery-impact", response_model=RecoveryImpactReport)
async def get_recovery_impact(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Retrieve admission recovery ROI and reactivated conversion impact."""
    return await ReportingService.get_recovery_impact(
        db=db, organisation_id=uuid.UUID(current_user.organisation_id)
    )
