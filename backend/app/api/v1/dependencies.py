from __future__ import annotations

import hmac
import uuid
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_async_db
from app.core.exceptions import AuthenticationError
from app.core.security import verify_token
from app.core.token_store import is_token_revoked
from app.models.membership import Membership
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)

# Higher index = more permissions
ROLE_HIERARCHY = {
    "viewer": 0,
    "auditor": 0,
    "counsellor": 1,
    "admission_manager": 2,
    "owner": 3,
    "super_admin": 4,
}


@dataclass
class CurrentUser:
    id: str
    email: str
    organisation_id: str
    role: str


async def get_db() -> AsyncSession:
    async for session in get_async_db():
        yield session


UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


async def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> CurrentUser:
    raw_token: str | None = None
    via_cookie = False

    if credentials and credentials.credentials:
        raw_token = credentials.credentials
    else:
        cookie_token = request.cookies.get(settings.ACCESS_COOKIE_NAME)
        if cookie_token:
            raw_token = cookie_token
            via_cookie = True

    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if via_cookie and request.method.upper() in UNSAFE_METHODS:
        csrf_cookie = request.cookies.get(settings.CSRF_COOKIE_NAME)
        csrf_header = request.headers.get("X-CSRF-Token")
        if not csrf_cookie or not csrf_header or not hmac.compare_digest(csrf_cookie, csrf_header):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CSRF token missing or invalid",
            )

    try:
        claims = verify_token(raw_token)
    except AuthenticationError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )

    if claims.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if await is_token_revoked(claims.get("jti")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id_str = claims.get("sub", "")
    org_id_str = claims.get("org", "")
    role = claims.get("role", "viewer")

    try:
        user_uuid = uuid.UUID(user_id_str)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid subject claim")

    user_res = await db.execute(select(User).where(User.id == user_uuid))
    user = user_res.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is inactive or deactivated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if org_id_str:
        try:
            org_uuid = uuid.UUID(org_id_str)
        except ValueError:
            raise HTTPException(status_code=401, detail="Invalid organisation claim")
        mem_res = await db.execute(
            select(Membership).where(
                Membership.organisation_id == org_uuid,
                Membership.user_id == user_uuid,
                Membership.is_active == True,
            )
        )
        membership = mem_res.scalar_one_or_none()
        if not membership:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Organisation membership is inactive or revoked",
            )
        role = membership.role

    return CurrentUser(
        id=str(user.id),
        email=user.email,
        organisation_id=org_id_str,
        role=role,
    )


def require_role(*allowed_roles: str):
    """Returns a dependency that checks if the current user has one of the allowed roles."""

    async def _check_role(
        current_user: Annotated[CurrentUser, Depends(get_current_user)],
    ) -> CurrentUser:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{current_user.role}' is not authorized for this action",
            )
        return current_user

    return _check_role
