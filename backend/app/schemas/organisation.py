from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator


VALID_PLANS = ("starter", "growth", "business")


class CreateOrganisationRequest(BaseModel):
    name: str


class OrganisationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    slug: str
    plan: str
    settings: dict[str, Any] | None = None
    is_active: bool
    created_at: datetime


class UpdateOrganisationRequest(BaseModel):
    name: str | None = None
    settings: dict[str, Any] | None = None


class UpdatePlanRequest(BaseModel):
    plan: str

    @field_validator("plan")
    @classmethod
    def validate_plan(cls, v: str) -> str:
        val = v.lower().strip()
        if val not in VALID_PLANS:
            raise ValueError(f"Plan must be one of: {', '.join(VALID_PLANS)}")
        return val


class OrganisationUsageResponse(BaseModel):
    organisation_id: UUID
    plan: str
    monthly_price_inr: int
    is_active: bool
    leads_used: int
    leads_limit: int
    seats_used: int
    seats_limit: int
    ai_used_this_month: int
    ai_limit: int
