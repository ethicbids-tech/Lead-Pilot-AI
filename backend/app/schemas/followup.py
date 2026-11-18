from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.lead import LeadResponse, LeadUserSummary


class FollowupTaskBase(BaseModel):
    lead_id: uuid.UUID
    title: str = Field(..., min_length=2, max_length=255)
    task_type: str = Field("Phone Call", max_length=50)
    scheduled_at: datetime
    priority: str = Field("Medium", max_length=20)
    assigned_to_id: uuid.UUID | None = None


class FollowupTaskCreate(FollowupTaskBase):
    pass


class FollowupTaskUpdate(BaseModel):
    title: str | None = Field(None, min_length=2, max_length=255)
    task_type: str | None = Field(None, max_length=50)
    scheduled_at: datetime | None = None
    priority: str | None = Field(None, max_length=20)
    assigned_to_id: uuid.UUID | None = None
    status: str | None = Field(None, max_length=50)


class FollowupCompleteRequest(BaseModel):
    outcome_notes: str = Field(..., min_length=2, description="Counsellor notes on call / meeting outcome")
    new_stage: str | None = Field(None, description="Optional pipeline stage update as a result of this follow-up")


class FollowupRescheduleRequest(BaseModel):
    new_scheduled_at: datetime
    reason: str = Field(..., min_length=2, description="Reason for rescheduling")


class FollowupTaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organisation_id: uuid.UUID
    lead_id: uuid.UUID
    assigned_to_id: uuid.UUID | None
    created_by_id: uuid.UUID | None
    title: str
    task_type: str
    scheduled_at: datetime
    status: str
    priority: str
    completed_at: datetime | None
    completed_by_id: uuid.UUID | None
    outcome_notes: str | None
    rescheduled_from_id: uuid.UUID | None
    reschedule_count: int
    is_escalated: bool
    escalated_at: datetime | None
    escalation_reason: str | None
    is_recovery: bool = False
    created_at: datetime
    updated_at: datetime

    is_overdue: bool = False
    lead: LeadResponse | None = None
    assigned_to: LeadUserSummary | None = None
    completed_by: LeadUserSummary | None = None


class FollowupSummaryResponse(BaseModel):
    pending_count: int
    overdue_count: int
    due_today_count: int
    completed_today_count: int
    escalated_count: int
