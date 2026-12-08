from __future__ import annotations

import re
import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.schemas.activity import ActivityResponse


def normalize_phone(phone: str) -> str:
    """Normalize phone numbers to digits only, stripping international prefixes and formatting."""
    digits = re.sub(r"\D", "", phone)
    if digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]
    elif digits.startswith("0") and len(digits) == 11:
        digits = digits[1:]
    return digits


class LeadUserSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    full_name: str
    email: str


class LeadBase(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str | None = Field(None, max_length=100)
    email: EmailStr | None = None
    phone: str = Field(..., min_length=7, max_length=50)
    alternate_phone: str | None = Field(None, max_length=50)
    course_of_interest: str | None = Field(None, max_length=255)
    source: str = Field("Direct", max_length=100)
    status: str = Field("New Enquiry", max_length=50)
    priority: str = Field("Warm", max_length=20)
    score: int = Field(50, ge=0, le=100)
    notes: str | None = None
    custom_fields: dict[str, Any] | None = None

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        clean = normalize_phone(v)
        if len(clean) < 7:
            raise ValueError("Phone number must contain at least 7 digits")
        return v.strip()


class LeadCreate(LeadBase):
    assigned_to_id: uuid.UUID | None = None


class LeadUpdate(BaseModel):
    first_name: str | None = Field(None, min_length=1, max_length=100)
    last_name: str | None = Field(None, max_length=100)
    email: EmailStr | None = None
    phone: str | None = Field(None, min_length=7, max_length=50)
    alternate_phone: str | None = Field(None, max_length=50)
    course_of_interest: str | None = Field(None, max_length=255)
    source: str | None = Field(None, max_length=100)
    status: str | None = Field(None, max_length=50)
    priority: str | None = Field(None, max_length=20)
    score: int | None = Field(None, ge=0, le=100)
    assigned_to_id: uuid.UUID | None = None
    notes: str | None = None
    custom_fields: dict[str, Any] | None = None
    is_active: bool | None = None
    is_opted_out: bool | None = None


class LeadAssignRequest(BaseModel):
    assigned_to_id: uuid.UUID | None = None


class LeadDuplicateCheckRequest(BaseModel):
    phone: str
    email: EmailStr | None = None


class LeadDuplicateCheckResponse(BaseModel):
    has_duplicate: bool
    duplicate_by: list[str] = []
    matched_lead_id: uuid.UUID | None = None
    matched_lead_name: str | None = None
    matched_lead_status: str | None = None


class LeadResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organisation_id: uuid.UUID
    first_name: str
    last_name: str | None
    email: str | None
    phone: str
    alternate_phone: str | None
    course_of_interest: str | None
    source: str
    status: str
    priority: str
    score: int
    assigned_to_id: uuid.UUID | None
    created_by_id: uuid.UUID | None
    notes: str | None
    custom_fields: dict[str, Any] | None
    is_active: bool
    last_contacted_at: datetime | None = None
    recovery_status: str | None = None
    recovery_score: int = 0
    recovery_category: str | None = None
    is_opted_out: bool = False
    opted_out_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    assigned_to: LeadUserSummary | None = None
    created_by: LeadUserSummary | None = None


class LeadDetailResponse(LeadResponse):
    activities: list[ActivityResponse] = []


class LeadListResponse(BaseModel):
    items: list[LeadResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class CSVImportRowResult(BaseModel):
    row_number: int
    status: str  # "imported", "skipped_duplicate", "failed"
    lead_id: uuid.UUID | None = None
    lead_name: str | None = None
    phone: str | None = None
    error: str | None = None


class CSVImportResult(BaseModel):
    total_rows: int
    imported_count: int
    skipped_duplicates_count: int
    failed_count: int
    results: list[CSVImportRowResult]
