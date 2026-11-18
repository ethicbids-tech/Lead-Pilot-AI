"""pipeline and followup tasks schema

Revision ID: 003
Revises: 002
Create Date: 2026-11-17 16:20:00.000000

"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "003"
down_revision: Union[str, None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # followup_tasks table
    op.create_table(
        "followup_tasks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organisations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("lead_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("leads.id", ondelete="CASCADE"), nullable=False),
        sa.Column("assigned_to_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("task_type", sa.String(50), nullable=False, server_default="Phone Call"),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(50), nullable=False, server_default="Pending"),
        sa.Column("priority", sa.String(20), nullable=False, server_default="Medium"),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("outcome_notes", sa.Text, nullable=True),
        sa.Column("rescheduled_from_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("followup_tasks.id", ondelete="SET NULL"), nullable=True),
        sa.Column("reschedule_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("is_escalated", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("escalated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("escalation_reason", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_followup_tasks_org_lead", "followup_tasks", ["organisation_id", "lead_id"])
    op.create_index("ix_followup_tasks_status", "followup_tasks", ["organisation_id", "status"])
    op.create_index("ix_followup_tasks_scheduled", "followup_tasks", ["organisation_id", "scheduled_at"])
    op.create_index("ix_followup_tasks_assigned", "followup_tasks", ["organisation_id", "assigned_to_id"])
    op.create_index("ix_followup_tasks_escalated", "followup_tasks", ["organisation_id", "is_escalated"])

    # Row-Level Security
    op.execute("ALTER TABLE followup_tasks ENABLE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY allow_all_followup_tasks ON followup_tasks USING (true) WITH CHECK (true)"
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS allow_all_followup_tasks ON followup_tasks")
    op.drop_table("followup_tasks")
