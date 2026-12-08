from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthenticationError, ConflictError, NotFoundError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
    verify_token,
)
from app.models.user import User
from app.schemas.auth import TokenResponse, UserResponse
from app.core.config import settings


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def register_user(
        self,
        email: str,
        password: str,
        full_name: str,
    ) -> User:
        # Check duplicate email
        result = await self.db.execute(select(User).where(User.email == email))
        existing = result.scalar_one_or_none()
        if existing:
            raise ConflictError("Email already registered")

        user = User(
            id=uuid.uuid4(),
            email=email,
            full_name=full_name,
            hashed_password=hash_password(password),
        )
        self.db.add(user)
        await self.db.flush()
        return user

    async def authenticate_user(self, email: str, password: str) -> User:
        result = await self.db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        if not user or not verify_password(password, user.hashed_password):
            raise AuthenticationError("Invalid email or password")
        if not user.is_active:
            raise AuthenticationError("Account is deactivated")
        return user

    def create_tokens(
        self,
        user: User,
        organisation_id: str,
        role: str,
    ) -> TokenResponse:
        access_token = create_access_token(
            user_id=str(user.id),
            organisation_id=organisation_id,
            role=role,
        )
        refresh_token = create_refresh_token(user_id=str(user.id))
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=UserResponse.model_validate(user),
        )

    async def refresh_tokens(
        self,
        refresh_token: str,
        organisation_id: str,
        role: str,
    ) -> TokenResponse:
        claims = verify_token(refresh_token)
        if claims.get("type") != "refresh":
            raise AuthenticationError("Invalid refresh token")
        user = await self.get_user_by_id(claims["sub"])
        if not user.is_active:
            raise AuthenticationError("Account is deactivated")
        return self.create_tokens(user, organisation_id, role)

    async def get_user_by_id(self, user_id: str) -> User:
        result = await self.db.execute(
            select(User).where(User.id == uuid.UUID(user_id))
        )
        user = result.scalar_one_or_none()
        if not user:
            raise NotFoundError("User not found")
        return user
