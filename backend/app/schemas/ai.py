from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.lead import LeadResponse, LeadUserSummary


class AIGenerateRequest(BaseModel):
    lead_id: uuid.UUID
    objective: str = Field("followup", description="Objective: followup, counselling_invite, fee_inquiry, reengagement")
    language: str = Field("en", description="'en' for English, 'ta' for Tamil, or 'bilingual' for English+Tamil")
    channel: str = Field("whatsapp", description="whatsapp, sms, or email")
    custom_instruction: str | None = Field(None, max_length=500, description="Optional counsellor note to guide the AI")


class AIEditRequest(BaseModel):
    edited_content: str = Field(..., min_length=5, description="Human-edited message content")


class AIMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organisation_id: uuid.UUID
    lead_id: uuid.UUID
    user_id: uuid.UUID | None
    task_id: uuid.UUID | None
    prompt_template: str
    language: str
    channel: str
    generated_content: str
    edited_content: str | None
    is_approved: bool
    approved_at: datetime | None
    approved_by_id: uuid.UUID | None
    provider: str
    model: str
    tokens_used: int
    created_at: datetime
    updated_at: datetime

    lead: LeadResponse | None = None
    user: LeadUserSummary | None = None
    approved_by: LeadUserSummary | None = None


class AIUsageResponse(BaseModel):
    used_this_month: int
    monthly_limit: int
    percent_used: float
    plan_tier: str
    can_generate: bool


class CommunicationTemplateCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    category: str = Field(..., max_length=50)
    channel: str = Field("whatsapp", max_length=20)
    language: str = Field("en", max_length=10)
    template_text: str = Field(..., min_length=10)
    variables: list[str] = []


class CommunicationTemplateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organisation_id: uuid.UUID
    name: str
    category: str
    channel: str
    language: str
    template_text: str
    variables: list[str] | None
    is_system: bool
    is_active: bool
    created_at: datetime
