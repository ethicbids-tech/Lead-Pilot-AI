from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.database import get_async_db
from app.core.exceptions import AuthenticationError, AuthorizationError
from app.core.security import verify_token
from sqlalchemy.ext.asyncio import AsyncSession

bearer_scheme = HTTPBearer(auto_error=False)

# Higher index = more permissions
ROLE_HIERARCHY = {
    "viewer": 0,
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


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> CurrentUser:
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        claims = verify_token(credentials.credentials)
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

    return CurrentUser(
        id=claims["sub"],
        email=claims.get("email", ""),
        organisation_id=claims.get("org", ""),
        role=claims.get("role", "viewer"),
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


async def get_db() -> AsyncSession:
    async for session in get_async_db():
        yield session
