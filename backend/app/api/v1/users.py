from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.dependencies import CurrentUser, get_current_user, get_db
from app.core.exceptions import AuthenticationError, ConflictError, NotFoundError
from app.core.security import hash_password, verify_password
from app.models.membership import Membership
from app.schemas.auth import UserResponse
from app.services.auth_service import AuthService
from sqlalchemy import func, select

router = APIRouter(prefix="/users", tags=["users"])


class UpdateUserRequest(BaseModel):
    full_name: str | None = Field(None, min_length=2, max_length=255)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    auth_service = AuthService(db)
    try:
        user = await auth_service.get_user_by_id(current_user.id)
        return UserResponse.model_validate(user)
    except NotFoundError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.patch("/me", response_model=UserResponse)
async def update_me(
    body: UpdateUserRequest,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    auth_service = AuthService(db)
    try:
        user = await auth_service.get_user_by_id(current_user.id)
        if body.full_name is not None:
            user.full_name = body.full_name.strip()
        await db.commit()
        await db.refresh(user)
        return UserResponse.model_validate(user)
    except NotFoundError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.post("/me/change-password", status_code=status.HTTP_200_OK)
async def change_password(
    body: ChangePasswordRequest,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    auth_service = AuthService(db)
    try:
        user = await auth_service.get_user_by_id(current_user.id)
        if not verify_password(body.current_password, user.hashed_password):
            raise AuthenticationError("Current password is incorrect")
        user.hashed_password = hash_password(body.new_password)
        await db.commit()
        return {"message": "Password updated successfully"}
    except (NotFoundError, AuthenticationError) as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.post("/me/deactivate", status_code=status.HTTP_200_OK)
async def deactivate_me(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    auth_service = AuthService(db)
    try:
        user = await auth_service.get_user_by_id(current_user.id)

        # Prevent sole owner from deactivating their account while org has no other owner
        mem_res = await db.execute(
            select(Membership).where(
                Membership.user_id == user.id,
                Membership.role == "owner",
                Membership.is_active == True,
            )
        )
        for own_mem in mem_res.scalars().all():
            other_owners = await db.execute(
                select(func.count(Membership.id)).where(
                    Membership.organisation_id == own_mem.organisation_id,
                    Membership.role == "owner",
                    Membership.is_active == True,
                    Membership.user_id != user.id,
                )
            )
            if int(other_owners.scalar_one() or 0) == 0:
                raise ConflictError(
                    "Cannot deactivate account while you are the sole owner of an organisation. Transfer ownership first."
                )

        user.is_active = False
        await db.commit()
        return {"message": "Account deactivated"}
    except (NotFoundError, ConflictError) as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)
