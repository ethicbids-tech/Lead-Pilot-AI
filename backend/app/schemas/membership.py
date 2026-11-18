from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr


class MembershipResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    role: str
    is_active: bool
    created_at: datetime
    user_email: str
    user_name: str


class InviteRequest(BaseModel):
    email: EmailStr
    role: str


class AcceptInviteRequest(BaseModel):
    token: str
