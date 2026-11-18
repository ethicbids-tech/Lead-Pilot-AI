from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ActivityCreate(BaseModel):
    activity_type: str = Field(..., min_length=2, max_length=50)
    title: str = Field(..., min_length=2, max_length=255)
    description: str | None = None
    metadata_info: dict[str, Any] | None = None


class ActivityUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    full_name: str
    email: str


class ActivityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    lead_id: uuid.UUID
    organisation_id: uuid.UUID
    user_id: uuid.UUID | None
    activity_type: str
    title: str
    description: str | None
    metadata_info: dict[str, Any] | None = None
    created_at: datetime
    user: ActivityUserResponse | None = None
