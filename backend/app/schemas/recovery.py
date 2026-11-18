from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ScoreFactor(BaseModel):
    name: str
    points: int
    reason: str
    impact_type: str = "positive"  # "positive", "negative", "neutral"


class LeadScoreExplanation(BaseModel):
    lead_id: uuid.UUID
    lead_name: str
    score: int = Field(..., ge=0, le=100)
    priority: str  # "Hot", "Warm", "Cold"
    factors: list[ScoreFactor]
    summary: str
    recommended_action: str


class MissedLeadItem(BaseModel):
    lead_id: uuid.UUID
    first_name: str
    last_name: str | None = None
    phone: str
    email: str | None = None
    course_of_interest: str | None = None
    created_at: datetime
    hours_uncontacted: int
    assigned_to_name: str | None = None


class OverdueRecoveryItem(BaseModel):
    task_id: uuid.UUID
    lead_id: uuid.UUID
    lead_name: str
    lead_phone: str
    course_of_interest: str | None = None
    task_title: str
    scheduled_at: datetime
    hours_overdue: int
    severity: str  # "critical", "urgent", "high"
    assigned_to_name: str | None = None
    reschedule_count: int = 0


class StalledLeadItem(BaseModel):
    lead_id: uuid.UUID
    name: str
    phone: str
    course_of_interest: str | None = None
    status: str
    days_inactive: int
    last_activity_at: datetime | None = None
    assigned_to_name: str | None = None


class CounsellingAwaitingItem(BaseModel):
    lead_id: uuid.UUID
    name: str
    phone: str
    course_of_interest: str | None = None
    scheduled_time: datetime | None = None
    days_overdue: int
    assigned_to_name: str | None = None


class RecoverySummary(BaseModel):
    missed_leads_count: int
    overdue_tasks_count: int
    stalled_leads_count: int
    counselling_awaiting_count: int
    total_at_risk: int
    recovery_health_score: int
    estimated_recoverable_admissions: int


class SuggestedRecoveryMessage(BaseModel):
    lead_id: uuid.UUID
    lead_name: str
    language: str  # "en", "ta"
    suggested_text: str
    channel: str = "whatsapp"


class GenerateRecoveryTasksRequest(BaseModel):
    lead_ids: list[uuid.UUID] | None = None
    category: str = "all"  # "all", "missed", "stalled", "counselling"
    assigned_to_id: uuid.UUID | None = None


class GenerateRecoveryTasksResponse(BaseModel):
    tasks_created: int
    recovery_task_ids: list[uuid.UUID]
    suggested_messages: list[SuggestedRecoveryMessage]
