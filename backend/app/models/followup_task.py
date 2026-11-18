from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.lead import Lead
    from app.models.organisation import Organisation
    from app.models.user import User


class FollowupTask(Base, TimestampMixin):
    __tablename__ = "followup_tasks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organisation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="CASCADE"),
        nullable=False,
    )
    lead_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("leads.id", ondelete="CASCADE"),
        nullable=False,
    )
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

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    task_type: Mapped[str] = mapped_column(String(50), default="Phone Call", nullable=False)
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    
    # Status: Pending, Completed, Cancelled, Rescheduled
    status: Mapped[str] = mapped_column(String(50), default="Pending", nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default="Medium", nullable=False)
    
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    outcome_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Rescheduling & Escalation tracking
    rescheduled_from_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("followup_tasks.id", ondelete="SET NULL"),
        nullable=True,
    )
    reschedule_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_escalated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    escalated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    escalation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Recovery flag
    is_recovery: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Relationships
    lead: Mapped[Lead] = relationship("Lead", lazy="selectin")
    assigned_to: Mapped[User | None] = relationship("User", foreign_keys=[assigned_to_id], lazy="selectin")
    completed_by: Mapped[User | None] = relationship("User", foreign_keys=[completed_by_id], lazy="selectin")
    created_by: Mapped[User | None] = relationship("User", foreign_keys=[created_by_id], lazy="selectin")

    __table_args__ = (
        Index("ix_followup_tasks_org_lead", "organisation_id", "lead_id"),
        Index("ix_followup_tasks_status", "organisation_id", "status"),
        Index("ix_followup_tasks_scheduled", "organisation_id", "scheduled_at"),
        Index("ix_followup_tasks_assigned", "organisation_id", "assigned_to_id"),
        Index("ix_followup_tasks_escalated", "organisation_id", "is_escalated"),
        Index("ix_followup_tasks_is_recovery", "organisation_id", "is_recovery"),
    )
