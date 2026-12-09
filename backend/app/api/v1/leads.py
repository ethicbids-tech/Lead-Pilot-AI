from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.dependencies import CurrentUser, get_current_user, get_db, require_role
from app.core.exceptions import (
    ConflictError,
    NotFoundError,
    TenantIsolationError,
    ValidationError,
)
from app.models.activity import Activity
from app.models.lead import Lead
from app.schemas.activity import ActivityCreate, ActivityResponse
from app.schemas.lead import (
    CSVImportResult,
    LeadAssignRequest,
    LeadCreate,
    LeadDetailResponse,
    LeadDuplicateCheckRequest,
    LeadDuplicateCheckResponse,
    LeadListResponse,
    LeadResponse,
    LeadUpdate,
)
from app.services.lead_service import LeadService

router = APIRouter(prefix="/leads", tags=["leads"])


@router.post("", response_model=LeadResponse, status_code=status.HTTP_201_CREATED)
async def create_lead(
    body: LeadCreate,
    current_user: Annotated[CurrentUser, Depends(require_role("super_admin", "owner", "admission_manager", "counsellor"))],
    db: Annotated[AsyncSession, Depends(get_db)],
    allow_duplicate: bool = Query(False, description="Allow creating despite duplicate detection"),
) -> Lead:
    svc = LeadService(db)
    try:
        lead = await svc.create_lead(
            organisation_id=uuid.UUID(current_user.organisation_id),
            creator_user_id=uuid.UUID(current_user.id),
            data=body,
            allow_duplicate=allow_duplicate,
        )
        await db.commit()
        await db.refresh(lead)
        return lead
    except ConflictError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except ValidationError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.get("", response_model=LeadListResponse)
async def list_leads(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    search: str | None = Query(None, description="Search by name, email, or phone"),
    status: str | None = Query(None, description="Filter by admission pipeline stage"),
    priority: str | None = Query(None, description="Filter by Hot, Warm, Cold"),
    assigned_to_id: uuid.UUID | None = Query(None, description="Filter by assigned counsellor"),
    course: str | None = Query(None, description="Filter by course of interest"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> LeadListResponse:
    svc = LeadService(db)
    items, total = await svc.list_leads(
        organisation_id=uuid.UUID(current_user.organisation_id),
        user_id=uuid.UUID(current_user.id),
        user_role=current_user.role,
        search=search,
        status=status,
        priority=priority,
        assigned_to_id=assigned_to_id,
        course=course,
        page=page,
        page_size=page_size,
    )
    total_pages = (total + page_size - 1) // page_size if total > 0 else 1
    return LeadListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post("/check-duplicates", response_model=LeadDuplicateCheckResponse)
async def check_duplicate_lead(
    body: LeadDuplicateCheckRequest,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> LeadDuplicateCheckResponse:
    svc = LeadService(db)
    return await svc.detect_duplicates(
        organisation_id=uuid.UUID(current_user.organisation_id),
        phone=body.phone,
        email=body.email,
    )


@router.get("/{lead_id}", response_model=LeadDetailResponse)
async def get_lead(
    lead_id: uuid.UUID,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Lead:
    svc = LeadService(db)
    try:
        lead = await svc.get_lead(
            lead_id=lead_id,
            organisation_id=uuid.UUID(current_user.organisation_id),
            user_id=uuid.UUID(current_user.id),
            user_role=current_user.role,
        )
        return lead
    except NotFoundError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except TenantIsolationError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.patch("/{lead_id}", response_model=LeadResponse)
async def update_lead(
    lead_id: uuid.UUID,
    body: LeadUpdate,
    current_user: Annotated[CurrentUser, Depends(require_role("super_admin", "owner", "admission_manager", "counsellor"))],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Lead:
    svc = LeadService(db)
    try:
        lead = await svc.update_lead(
            lead_id=lead_id,
            organisation_id=uuid.UUID(current_user.organisation_id),
            user_id=uuid.UUID(current_user.id),
            user_role=current_user.role,
            data=body,
        )
        await db.commit()
        await db.refresh(lead)
        return lead
    except (NotFoundError, ConflictError, TenantIsolationError, ValidationError) as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.post("/{lead_id}/assign", response_model=LeadResponse)
async def assign_lead(
    lead_id: uuid.UUID,
    body: LeadAssignRequest,
    current_user: Annotated[CurrentUser, Depends(require_role("super_admin", "owner", "admission_manager"))],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Lead:
    svc = LeadService(db)
    try:
        lead = await svc.assign_lead(
            lead_id=lead_id,
            organisation_id=uuid.UUID(current_user.organisation_id),
            actor_user_id=uuid.UUID(current_user.id),
            actor_role=current_user.role,
            target_user_id=body.assigned_to_id,
        )
        await db.commit()
        await db.refresh(lead)
        return lead
    except (NotFoundError, TenantIsolationError, ValidationError) as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.delete("/{lead_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_lead(
    lead_id: uuid.UUID,
    current_user: Annotated[CurrentUser, Depends(require_role("super_admin", "owner", "admission_manager"))],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    svc = LeadService(db)
    try:
        await svc.delete_lead(
            lead_id=lead_id,
            organisation_id=uuid.UUID(current_user.organisation_id),
            user_id=uuid.UUID(current_user.id),
            user_role=current_user.role,
        )
        await db.commit()
    except (NotFoundError, TenantIsolationError) as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.post("/import-csv", response_model=CSVImportResult)
async def import_csv_leads(
    current_user: Annotated[CurrentUser, Depends(require_role("super_admin", "owner", "admission_manager"))],
    db: Annotated[AsyncSession, Depends(get_db)],
    file: UploadFile = File(...),
    skip_duplicates: bool = Form(True),
    default_course: str | None = Form(None),
) -> CSVImportResult:
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are supported")

    max_csv_bytes = 5 * 1024 * 1024  # 5 MB
    content_bytes = await file.read(max_csv_bytes + 1)
    if len(content_bytes) > max_csv_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="CSV file exceeds maximum allowed size of 5 MB",
        )
    if not content_bytes.strip():
        raise HTTPException(status_code=400, detail="CSV file is empty")
    try:
        csv_text = content_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        csv_text = content_bytes.decode("latin-1")

    svc = LeadService(db)
    try:
        result = await svc.import_csv(
            organisation_id=uuid.UUID(current_user.organisation_id),
            user_id=uuid.UUID(current_user.id),
            csv_content=csv_text,
            skip_duplicates=skip_duplicates,
            default_course=default_course,
        )
        await db.commit()
        return result
    except ValidationError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.get("/{lead_id}/activities", response_model=list[ActivityResponse])
async def get_lead_activities(
    lead_id: uuid.UUID,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[Activity]:
    svc = LeadService(db)
    try:
        lead = await svc.get_lead(
            lead_id=lead_id,
            organisation_id=uuid.UUID(current_user.organisation_id),
            user_id=uuid.UUID(current_user.id),
            user_role=current_user.role,
        )
        return lead.activities
    except (NotFoundError, TenantIsolationError) as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.post("/{lead_id}/activities", response_model=ActivityResponse, status_code=status.HTTP_201_CREATED)
async def create_lead_activity(
    lead_id: uuid.UUID,
    body: ActivityCreate,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Activity:
    from datetime import datetime, timezone
    from app.services.activity_service import ActivityService
    from app.services.lead_scoring_service import LeadScoringService

    svc = LeadService(db)
    try:
        lead = await svc.get_lead(
            lead_id=lead_id,
            organisation_id=uuid.UUID(current_user.organisation_id),
            user_id=uuid.UUID(current_user.id),
            user_role=current_user.role,
        )
    except (NotFoundError, TenantIsolationError) as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)

    act_service = ActivityService(db)
    activity = await act_service.log_activity(
        organisation_id=uuid.UUID(current_user.organisation_id),
        lead_id=lead_id,
        user_id=uuid.UUID(current_user.id),
        activity_type=body.activity_type,
        title=body.title,
        description=body.description,
        metadata_info=body.metadata_info,
    )

    # Update lead last_contacted_at
    lead.last_contacted_at = datetime.now(timezone.utc)
    
    # Recalculate lead score dynamically
    activities = list(lead.activities) + [activity]
    explanation = LeadScoringService.calculate_score(lead, activities)
    lead.score = explanation.score
    lead.priority = explanation.priority

    await db.commit()
    await db.refresh(activity)
    return activity
