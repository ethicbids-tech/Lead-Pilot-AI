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
from app.schemas.ai import (
    AIEditRequest,
    AIGenerateRequest,
    AIMessageResponse,
    AIUsageResponse,
    CommunicationTemplateCreate,
    CommunicationTemplateResponse,
)
from app.services.ai_service import AIService

router = APIRouter(prefix="/ai", tags=["ai"])


@router.post("/generate", response_model=AIMessageResponse, status_code=status.HTTP_201_CREATED)
async def generate_message(
    body: AIGenerateRequest,
    current_user: Annotated[
        CurrentUser,
        Depends(require_role("super_admin", "owner", "admission_manager", "counsellor")),
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    svc = AIService(db)
    try:
        record = await svc.generate_message(
            organisation_id=uuid.UUID(current_user.organisation_id),
            user_id=uuid.UUID(current_user.id),
            user_role=current_user.role,
            request=body,
        )
        await db.commit()
        await db.refresh(record)
        return record
    except (NotFoundError, ConflictError, TenantIsolationError, ValidationError) as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.get("/messages", response_model=list[AIMessageResponse])
async def list_generated_messages(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    lead_id: uuid.UUID | None = Query(None, description="Filter by lead ID"),
    limit: int = Query(50, ge=1, le=100),
):
    svc = AIService(db)
    records = await svc.list_messages(
        organisation_id=uuid.UUID(current_user.organisation_id),
        lead_id=lead_id,
        limit=limit,
    )
    return records


@router.patch("/messages/{message_id}", response_model=AIMessageResponse)
async def edit_generated_message(
    message_id: uuid.UUID,
    body: AIEditRequest,
    current_user: Annotated[
        CurrentUser,
        Depends(require_role("super_admin", "owner", "admission_manager", "counsellor")),
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    svc = AIService(db)
    try:
        record = await svc.edit_message(
            generation_id=message_id,
            organisation_id=uuid.UUID(current_user.organisation_id),
            user_id=uuid.UUID(current_user.id),
            user_role=current_user.role,
            edited_content=body.edited_content,
        )
        await db.commit()
        await db.refresh(record)
        return record
    except (NotFoundError, TenantIsolationError) as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.post("/messages/{message_id}/approve", response_model=AIMessageResponse)
async def approve_generated_message(
    message_id: uuid.UUID,
    current_user: Annotated[
        CurrentUser,
        Depends(require_role("super_admin", "owner", "admission_manager", "counsellor")),
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    svc = AIService(db)
    try:
        record = await svc.approve_message(
            generation_id=message_id,
            organisation_id=uuid.UUID(current_user.organisation_id),
            user_id=uuid.UUID(current_user.id),
            user_role=current_user.role,
        )
        await db.commit()
        await db.refresh(record)
        return record
    except (NotFoundError, TenantIsolationError) as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.get("/usage", response_model=AIUsageResponse)
async def get_ai_usage(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    svc = AIService(db)
    try:
        return await svc.get_usage(organisation_id=uuid.UUID(current_user.organisation_id))
    except NotFoundError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.get("/templates", response_model=list[CommunicationTemplateResponse])
async def list_templates(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    language: str | None = Query(None, description="'en' or 'ta'"),
):
    svc = AIService(db)
    templates = await svc.get_templates(
        organisation_id=uuid.UUID(current_user.organisation_id),
        language=language,
    )
    await db.commit()
    return templates


@router.post("/templates", response_model=CommunicationTemplateResponse, status_code=status.HTTP_201_CREATED)
async def create_template(
    body: CommunicationTemplateCreate,
    current_user: Annotated[
        CurrentUser,
        Depends(require_role("super_admin", "owner", "admission_manager")),
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    svc = AIService(db)
    tmpl = await svc.create_template(
        organisation_id=uuid.UUID(current_user.organisation_id),
        data=body,
    )
    await db.commit()
    await db.refresh(tmpl)
    return tmpl
