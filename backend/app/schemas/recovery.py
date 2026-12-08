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


class RecoveryScoreDetail(BaseModel):
    lead_id: uuid.UUID
    lead_name: str
    recovery_score: int = Field(..., ge=0, le=100)
    recovery_category: str  # URGENT RECOVERY, HIGH PRIORITY, FOLLOW-UP DUE, RE-ENGAGEMENT, APPLICATION RECOVERY, COUNSELLING RECOVERY, HEALTHY PIPELINE
    is_eligible_for_outreach: bool
    factors: list[ScoreFactor]
    explanation: str
    recommended_action: str
    days_inactive: int = 0
    unanswered_followups_count: int = 0
    deadline_proximity_days: int | None = None


class RecoveryOverview(BaseModel):
    urgent_recovery_count: int
    high_priority_count: int
    followup_due_count: int
    re_engagement_count: int
    application_recovery_count: int
    counselling_recovery_count: int
    healthy_pipeline_count: int
    total_at_risk: int
    recovery_health_score: int
    estimated_recoverable_admissions: int


class RecoveryQueueItem(BaseModel):
    lead_id: uuid.UUID
    student_name: str
    phone: str
    email: str | None = None
    course: str | None = None
    source: str
    pipeline_stage: str
    recovery_category: str
    recovery_score: int
    last_contact_date: datetime | None = None
    days_inactive: int
    assigned_counsellor_id: uuid.UUID | None = None
    assigned_counsellor_name: str | None = None
    recommended_action: str
    is_eligible_for_outreach: bool
    is_opted_out: bool = False


class RecoveryQueueResponse(BaseModel):
    items: list[RecoveryQueueItem]
    total: int
    page: int
    page_size: int
    total_pages: int


class RecoveryActionRequest(BaseModel):
    action_type: str  # "assign_counsellor", "schedule_followup", "mark_contacted", "change_stage", "record_activity", "opt_out"
    assigned_to_id: uuid.UUID | None = None
    followup_title: str | None = None
    followup_type: str | None = "Admission Recovery Call"
    scheduled_at: datetime | None = None
    new_stage: str | None = None
    stage_reason: str | None = None
    activity_type: str | None = None
    notes: str | None = None


class RecoveryActionResponse(BaseModel):
    success: bool
    message: str
    lead_id: uuid.UUID
    updated_recovery_score: int
    updated_recovery_category: str
    activity_id: uuid.UUID | None = None


class RecoveryLeadDetail(BaseModel):
    lead_id: uuid.UUID
    student_name: str
    phone: str
    email: str | None = None
    course: str | None = None
    pipeline_stage: str
    assigned_counsellor_id: uuid.UUID | None = None
    assigned_counsellor_name: str | None = None
    is_opted_out: bool = False
    score_detail: RecoveryScoreDetail
    activities: list[dict[str, Any]] = []
    tasks: list[dict[str, Any]] = []
    dynamic_recommendation: str


class RecoveryAnalyticsResponse(BaseModel):
    category_distribution: list[dict[str, Any]]
    course_recovery_stats: list[dict[str, Any]]
    recovery_conversion_rate: float
    total_at_risk: int
    total_recovered: int
    recovery_health_score: int


class RecoveryRecommendationResponse(BaseModel):
    lead_id: uuid.UUID
    student_name: str
    recommended_action: str
    dynamic_recommendation: str
    recovery_category: str
    recovery_score: int
    is_eligible_for_outreach: bool
    explanation: str


class RecoveryGenerateMessageRequest(BaseModel):
    scenario: str = Field(
        "initial_enquiry",
        description="Scenario: initial_enquiry, course_info, fee_structure, counselling_invitation, missed_counselling, application_completion, inactive_reengagement, deadline_reminder, scholarship_info",
    )
    language: str = Field("en", description="'en' (English), 'ta' (Tamil), or 'bilingual' (English + Tamil)")
    channel: str = Field("whatsapp", description="whatsapp, sms, or email")
    custom_instruction: str | None = Field(None, max_length=500, description="Optional counselor note")


class RecoveryGenerateMessageResponse(BaseModel):
    id: uuid.UUID
    lead_id: uuid.UUID
    scenario: str
    language: str
    channel: str
    generated_content: str
    recommendation_reason: str
    is_approved: bool
    created_at: datetime



