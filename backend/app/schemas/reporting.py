from __future__ import annotations

import uuid
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class FunnelStageMetric(BaseModel):
    stage: str
    count: int
    percentage_of_total: float
    conversion_from_previous: float


class AdmissionFunnelReport(BaseModel):
    total_enquiries: int
    total_admissions: int
    overall_conversion_rate: float
    stages: list[FunnelStageMetric]


class SourceMetric(BaseModel):
    source: str
    total_leads: int
    admissions_confirmed: int
    conversion_rate: float


class CourseMetric(BaseModel):
    course: str
    total_enquiries: int
    admissions_confirmed: int
    conversion_rate: float


class CounsellorScorecard(BaseModel):
    user_id: uuid.UUID
    counsellor_name: str
    counsellor_email: str
    role: str
    assigned_leads: int
    contacted_within_sla: int
    sla_compliance_rate: float  # % contacted within 24h SLA
    overdue_tasks_count: int
    completed_tasks_count: int
    admissions_confirmed: int
    conversion_rate: float  # (admissions / assigned_leads) * 100
    avg_first_contact_hours: float
    performance_tier: str  # "Top Performer", "Strong", "Needs Coaching"


class DropReasonMetric(BaseModel):
    reason: str
    count: int
    percentage: float


class RecoveryImpactReport(BaseModel):
    total_at_risk_flagged: int
    recovery_tasks_initiated: int
    successfully_reactivated: int
    recovered_admissions: int
    recovery_conversion_rate: float
    estimated_recovered_revenue_inr: int


class ExecutiveAdmissionReport(BaseModel):
    funnel: AdmissionFunnelReport
    sources: list[SourceMetric]
    courses: list[CourseMetric]
    counsellors: list[CounsellorScorecard]
    drop_reasons: list[DropReasonMetric]
    recovery_impact: RecoveryImpactReport
