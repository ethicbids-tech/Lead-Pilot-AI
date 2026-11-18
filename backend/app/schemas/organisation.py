from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class CreateOrganisationRequest(BaseModel):
    name: str


class OrganisationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    slug: str
    plan: str
    is_active: bool
    created_at: datetime


class UpdateOrganisationRequest(BaseModel):
    name: str | None = None
    settings: dict[str, Any] | None = None
