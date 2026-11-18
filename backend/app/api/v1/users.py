from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.dependencies import CurrentUser, get_current_user, get_db
from app.core.exceptions import NotFoundError
from app.schemas.auth import UserResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/users", tags=["users"])


class UpdateMeRequest:
    full_name: str | None = None


from pydantic import BaseModel


class UpdateUserRequest(BaseModel):
    full_name: str | None = None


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
            user.full_name = body.full_name
        await db.commit()
        await db.refresh(user)
        return UserResponse.model_validate(user)
    except NotFoundError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)
