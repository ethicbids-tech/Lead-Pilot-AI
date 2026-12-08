from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, computed_field, field_validator


INVITE_ALLOWED_ROLES = ("counsellor", "admission_manager", "auditor", "viewer")
MEMBER_ASSIGNABLE_ROLES = ("owner", "admission_manager", "counsellor", "auditor", "viewer")


class MembershipResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    role: str
    is_active: bool
    created_at: datetime
    user_email: str
    user_name: str


class UpdateMemberRequest(BaseModel):
    role: str | None = None
    is_active: bool | None = None

    @field_validator("role")
    @classmethod
    def validate_member_role(cls, v: str | None) -> str | None:
        if v is not None and v not in MEMBER_ASSIGNABLE_ROLES:
            raise ValueError(
                f"Role must be one of: {', '.join(MEMBER_ASSIGNABLE_ROLES)}"
            )
        return v


class InviteRequest(BaseModel):
    email: EmailStr
    role: str

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        if v not in INVITE_ALLOWED_ROLES:
            raise ValueError(
                f"Role must be one of: {', '.join(INVITE_ALLOWED_ROLES)}"
            )
        return v


class AcceptInviteRequest(BaseModel):
    token: str


class InviteResponse(BaseModel):
    """Returned when listing or reading invites. Never includes the raw token."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organisation_id: UUID
    email: str
    role: str
    is_used: bool
    is_revoked: bool
    delivery_status: str = "pending"
    delivery_error: str | None = None
    expires_at: datetime
    created_at: datetime
    invited_by_id: UUID | None = None

    @computed_field
    @property
    def status(self) -> str:
        if self.is_revoked:
            return "revoked"
        if self.is_used:
            return "accepted"
        exp = self.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        if exp < datetime.now(timezone.utc):
            return "expired"
        return "pending"


class InviteCreateResponse(BaseModel):
    """Returned on initial invite creation. Includes accept_url (contains raw token)."""
    id: UUID
    email: str
    role: str
    expires_at: datetime
    accept_url: str
    email_sent: bool = True
    message: str = "Invitation created successfully"


class AcceptInviteResponse(BaseModel):
    message: str
    role: str
    organisation_id: UUID
