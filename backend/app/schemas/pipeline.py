from __future__ import annotations

import uuid
from typing import Any

from pydantic import BaseModel, Field

from app.schemas.lead import LeadResponse


PIPELINE_STAGES_ORDER: list[str] = [
    "New Enquiry",
    "Contact Pending",
    "Contacted",
    "Interested",
    "Counselling Scheduled",
    "Counselling Completed",
    "Application Started",
    "Application Submitted",
    "Admission Confirmed",
    "Not Interested",
    "Lost",
]


class StageTransitionRequest(BaseModel):
    lead_id: uuid.UUID
    to_stage: str = Field(..., description="Target pipeline stage")
    reason: str | None = Field(None, description="Reason for transition (mandatory for Lost / Not Interested)")
    notes: str | None = Field(None, description="Additional context or counsellor comments")


class StageColumn(BaseModel):
    stage: str
    order: int
    leads: list[LeadResponse]
    count: int


class PipelineBoardResponse(BaseModel):
    stages: list[StageColumn]
    total_leads: int
