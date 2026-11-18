from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.dependencies import CurrentUser, get_current_user, get_db
from app.core.exceptions import (
    AuthorizationError,
    ConflictError,
    NotFoundError,
    TenantIsolationError,
)
from app.schemas.membership import AcceptInviteRequest, InviteRequest, MembershipResponse
from app.schemas.organisation import (
    CreateOrganisationRequest,
    OrganisationResponse,
    UpdateOrganisationRequest,
)
from app.services.organisation_service import OrganisationService

router = APIRouter(prefix="/organisations", tags=["organisations"])


@router.post("", response_model=OrganisationResponse, status_code=status.HTTP_201_CREATED)
async def create_organisation(
    body: CreateOrganisationRequest,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    svc = OrganisationService(db)
    try:
        org = await svc.create_organisation(name=body.name, owner_user_id=current_user.id)
        await db.commit()
        await db.refresh(org)
        return OrganisationResponse.model_validate(org)
    except ConflictError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.get("", response_model=list[OrganisationResponse])
async def list_organisations(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    svc = OrganisationService(db)
    orgs = await svc.get_user_organisations(user_id=current_user.id)
    return [OrganisationResponse.model_validate(o) for o in orgs]


@router.get("/{org_id}", response_model=OrganisationResponse)
async def get_organisation(
    org_id: UUID,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    svc = OrganisationService(db)
    try:
        org = await svc.get_organisation(org_id=org_id, user_id=current_user.id)
        return OrganisationResponse.model_validate(org)
    except (TenantIsolationError, AuthorizationError) as e:
        raise HTTPException(status_code=403, detail=e.detail)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=e.detail)


@router.patch("/{org_id}", response_model=OrganisationResponse)
async def update_organisation(
    org_id: UUID,
    body: UpdateOrganisationRequest,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    svc = OrganisationService(db)
    try:
        org = await svc.update_organisation(
            org_id=org_id,
            user_id=current_user.id,
            name=body.name,
            settings=body.settings,
        )
        await db.commit()
        await db.refresh(org)
        return OrganisationResponse.model_validate(org)
    except (TenantIsolationError, AuthorizationError) as e:
        raise HTTPException(status_code=403, detail=e.detail)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=e.detail)


@router.post("/{org_id}/invite", status_code=status.HTTP_201_CREATED)
async def invite_member(
    org_id: UUID,
    body: InviteRequest,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    svc = OrganisationService(db)
    try:
        invite = await svc.invite_member(
            org_id=org_id,
            inviter_user_id=current_user.id,
            email=body.email,
            role=body.role,
        )
        await db.commit()
        return {"token": invite.token, "email": invite.email, "role": invite.role}
    except AuthorizationError as e:
        raise HTTPException(status_code=403, detail=e.detail)


@router.post("/invites/accept", status_code=status.HTTP_200_OK)
@router.post("/{org_id}/accept-invite", status_code=status.HTTP_200_OK)
async def accept_invite(
    body: AcceptInviteRequest,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    org_id: UUID | None = None,
):
    svc = OrganisationService(db)
    try:
        membership = await svc.accept_invite(token=body.token, user_id=current_user.id)
        await db.commit()
        return {"message": "Successfully joined the organisation", "role": membership.role}
    except (NotFoundError, ConflictError) as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)
