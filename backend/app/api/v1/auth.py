from __future__ import annotations

import hmac
import secrets
import uuid
from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.dependencies import CurrentUser, get_current_user, get_db
from app.core.config import settings
from app.core.exceptions import (
    AuthenticationError,
    ConflictError,
    NotFoundError,
)
from app.core.security import verify_token
from app.core.token_store import is_token_revoked, revoke_token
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


def _is_secure_cookie(request: Request) -> bool:
    if settings.COOKIE_SECURE is not None:
        return settings.COOKIE_SECURE
    return (
        settings.ENVIRONMENT in ("staging", "production")
        or request.url.scheme == "https"
        or request.headers.get("x-forwarded-proto", "").lower() == "https"
    )


def _set_auth_cookies(response: Response, request: Request, tokens: TokenResponse) -> None:
    secure = _is_secure_cookie(request)
    samesite = settings.COOKIE_SAMESITE.lower()
    if samesite not in ("lax", "strict", "none"):
        samesite = "lax"
    domain = settings.COOKIE_DOMAIN or None

    response.set_cookie(
        key=settings.ACCESS_COOKIE_NAME,
        value=tokens.access_token,
        httponly=True,
        secure=secure,
        samesite=samesite,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
        domain=domain,
    )
    response.set_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        value=tokens.refresh_token,
        httponly=True,
        secure=secure,
        samesite=samesite,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        path="/api/v1/auth",
        domain=domain,
    )
    response.set_cookie(
        key=settings.CSRF_COOKIE_NAME,
        value=secrets.token_urlsafe(32),
        httponly=False,
        secure=secure,
        samesite=samesite,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        path="/",
        domain=domain,
    )


def _clear_auth_cookies(response: Response, request: Request) -> None:
    secure = _is_secure_cookie(request)
    samesite = settings.COOKIE_SAMESITE.lower()
    if samesite not in ("lax", "strict", "none"):
        samesite = "lax"
    domain = settings.COOKIE_DOMAIN or None

    response.delete_cookie(
        key=settings.ACCESS_COOKIE_NAME, path="/", domain=domain, secure=secure, samesite=samesite
    )
    response.delete_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        path="/api/v1/auth",
        domain=domain,
        secure=secure,
        samesite=samesite,
    )
    response.delete_cookie(
        key=settings.CSRF_COOKIE_NAME, path="/", domain=domain, secure=secure, samesite=samesite
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: Request,
    response: Response,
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

        tokens = auth_service.create_tokens(
            user=user,
            organisation_id=str(org.id),
            role="owner",
        )
        _set_auth_cookies(response, request, tokens)
        return tokens
    except ConflictError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except Exception as e:
        await db.rollback()
        raise


@router.post("/login", response_model=TokenResponse)
async def login(
    request: Request,
    response: Response,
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
        tokens = auth_service.create_tokens(user=user, organisation_id=org_id, role=role)
        _set_auth_cookies(response, request, tokens)
        return tokens
    except AuthenticationError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    request: Request,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db)],
    body: RefreshRequest | None = Body(default=None),
):
    auth_service = AuthService(db)
    try:
        body_token = body.refresh_token if body and body.refresh_token else None
        cookie_token = request.cookies.get(settings.REFRESH_COOKIE_NAME)
        raw_refresh = body_token or cookie_token
        if not raw_refresh:
            raise HTTPException(status_code=401, detail="Refresh token required")

        if not body_token and cookie_token:
            csrf_cookie = request.cookies.get(settings.CSRF_COOKIE_NAME)
            csrf_header = request.headers.get("X-CSRF-Token")
            if not csrf_cookie or not csrf_header or not hmac.compare_digest(csrf_cookie, csrf_header):
                raise HTTPException(status_code=403, detail="CSRF token missing or invalid")

        claims = verify_token(raw_refresh)
        if claims.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid refresh token")

        old_jti = claims.get("jti")
        if await is_token_revoked(old_jti):
            raise HTTPException(status_code=401, detail="Refresh token has been revoked")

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

        # Rotate: revoke consumed refresh token before issuing a new pair
        await revoke_token(old_jti, claims.get("exp"))
        await db.commit()
        tokens = auth_service.create_tokens(user=user, organisation_id=org_id, role=role)
        _set_auth_cookies(response, request, tokens)
        return tokens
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
    request: Request,
    response: Response,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
):
    auth_header = request.headers.get("authorization", "")
    raw_access = (
        auth_header.split(" ", 1)[1].strip()
        if auth_header.lower().startswith("bearer ")
        else request.cookies.get(settings.ACCESS_COOKIE_NAME)
    )
    if raw_access:
        try:
            claims = verify_token(raw_access)
            await revoke_token(claims.get("jti"), claims.get("exp"))
        except AuthenticationError:
            pass

    raw_refresh = request.cookies.get(settings.REFRESH_COOKIE_NAME)
    if raw_refresh:
        try:
            rclaims = verify_token(raw_refresh)
            await revoke_token(rclaims.get("jti"), rclaims.get("exp"))
        except AuthenticationError:
            pass

    _clear_auth_cookies(response, request)
    return None
