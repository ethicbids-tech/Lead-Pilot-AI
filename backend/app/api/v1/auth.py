from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.dependencies import CurrentUser, get_current_user, get_db
from app.core.exceptions import (
    AuthenticationError,
    ConflictError,
    NotFoundError,
)
from app.models.membership import Membership
from app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.services.auth_service import AuthService
from app.services.organisation_service import OrganisationService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: Request,
    body: RegisterRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    auth_service = AuthService(db)
    org_service = OrganisationService(db)
    try:
        user = await auth_service.register_user(
            email=body.email,
            password=body.password,
            full_name=body.full_name,
        )
        org = await org_service.create_organisation(
            name=body.organisation_name,
            owner_user_id=user.id,
        )
        await db.commit()
        # Refresh to get updated_at etc.
        await db.refresh(user)
        await db.refresh(org)

        return auth_service.create_tokens(
            user=user,
            organisation_id=str(org.id),
            role="owner",
        )
    except ConflictError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except Exception as e:
        await db.rollback()
        raise


@router.post("/login", response_model=TokenResponse)
async def login(
    body: LoginRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    organisation_id: str | None = Query(None, description="Optional target organisation ID"),
):
    auth_service = AuthService(db)
    try:
        user = await auth_service.authenticate_user(body.email, body.password)

        # Get active membership (specific org if requested, or user's first)
        query = select(Membership).where(
            Membership.user_id == user.id,
            Membership.is_active == True,
        )
        if organisation_id:
            try:
                target_uuid = uuid.UUID(organisation_id)
                query = query.where(Membership.organisation_id == target_uuid)
            except ValueError:
                pass

        result = await db.execute(query)
        membership = result.scalars().first()
        org_id = str(membership.organisation_id) if membership else ""
        role = membership.role if membership else "viewer"

        await db.commit()
        return auth_service.create_tokens(user=user, organisation_id=org_id, role=role)
    except AuthenticationError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    body: RefreshRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    auth_service = AuthService(db)
    try:
        from app.core.security import verify_token
        claims = verify_token(body.refresh_token)
        if claims.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid refresh token")

        user = await auth_service.get_user_by_id(claims["sub"])
        if not user.is_active:
            raise AuthenticationError("Account is deactivated")

        # Get membership
        result = await db.execute(
            select(Membership).where(
                Membership.user_id == user.id,
                Membership.is_active == True,
            )
        )
        membership = result.scalars().first()
        org_id = str(membership.organisation_id) if membership else ""
        role = membership.role if membership else "viewer"

        await db.commit()
        return auth_service.create_tokens(user=user, organisation_id=org_id, role=role)
    except AuthenticationError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except NotFoundError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.get("/me", response_model=UserResponse)
async def me(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    auth_service = AuthService(db)
    try:
        user = await auth_service.get_user_by_id(current_user.id)
        return UserResponse.model_validate(user)
    except NotFoundError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
):
    # JWT is stateless; client discards token. Future: blacklist tokens in Redis.
    return None
