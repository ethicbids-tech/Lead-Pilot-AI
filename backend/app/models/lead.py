from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.activity import Activity
    from app.models.organisation import Organisation
    from app.models.user import User


class Lead(Base, TimestampMixin):
    __tablename__ = "leads"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organisation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="CASCADE"),
        nullable=False,
    )
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str] = mapped_column(String(50), nullable=False)
    alternate_phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    
    course_of_interest: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source: Mapped[str] = mapped_column(String(100), default="Direct", nullable=False)
    
    # Admission pipeline stage
    status: Mapped[str] = mapped_column(String(50), default="New Enquiry", nullable=False)
    
    # Intelligence classification: Hot, Warm, Cold
    priority: Mapped[str] = mapped_column(String(20), default="Warm", nullable=False)
    score: Mapped[int] = mapped_column(Integer, default=50, nullable=False)
    
    # Assignments & ownership
    assigned_to_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    custom_fields: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    
    # Recovery intelligence
    last_contacted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    recovery_status: Mapped[str | None] = mapped_column(String(50), nullable=True)
    recovery_score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    recovery_category: Mapped[str | None] = mapped_column(String(50), nullable=True)
    is_opted_out: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    opted_out_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    assigned_to: Mapped[User | None] = relationship("User", foreign_keys=[assigned_to_id], lazy="selectin")
    created_by: Mapped[User | None] = relationship("User", foreign_keys=[created_by_id], lazy="selectin")
    activities: Mapped[list[Activity]] = relationship("Activity", back_populates="lead", cascade="all, delete-orphan", lazy="selectin")

    __table_args__ = (
        Index("ix_leads_organisation_id", "organisation_id"),
        Index("ix_leads_phone", "organisation_id", "phone"),
        Index("ix_leads_email", "organisation_id", "email"),
        Index("ix_leads_status", "organisation_id", "status"),
        Index("ix_leads_assigned_to", "organisation_id", "assigned_to_id"),
        Index("ix_leads_created_at", "organisation_id", "created_at"),
        Index("ix_leads_last_contacted_at", "organisation_id", "last_contacted_at"),
        Index("ix_leads_recovery_status", "organisation_id", "recovery_status"),
        Index("ix_leads_recovery_score", "organisation_id", "recovery_score"),
        Index("ix_leads_recovery_category", "organisation_id", "recovery_category"),
        Index("ix_leads_is_opted_out", "organisation_id", "is_opted_out"),
    )
