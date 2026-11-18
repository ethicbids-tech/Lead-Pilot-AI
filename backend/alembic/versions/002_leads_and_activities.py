"""leads and activities schema

Revision ID: 002
Revises: 001
Create Date: 2026-11-17 16:05:00.000000

"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # leads table
    op.create_table(
        "leads",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organisations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("first_name", sa.String(100), nullable=False),
        sa.Column("last_name", sa.String(100), nullable=True),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("phone", sa.String(50), nullable=False),
        sa.Column("alternate_phone", sa.String(50), nullable=True),
        sa.Column("course_of_interest", sa.String(255), nullable=True),
        sa.Column("source", sa.String(100), nullable=False, server_default="Direct"),
        sa.Column("status", sa.String(50), nullable=False, server_default="New Enquiry"),
        sa.Column("priority", sa.String(20), nullable=False, server_default="Warm"),
        sa.Column("score", sa.Integer, nullable=False, server_default="50"),
        sa.Column("assigned_to_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("custom_fields", postgresql.JSONB, nullable=True),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_leads_organisation_id", "leads", ["organisation_id"])
    op.create_index("ix_leads_phone", "leads", ["organisation_id", "phone"])
    op.create_index("ix_leads_email", "leads", ["organisation_id", "email"])
    op.create_index("ix_leads_status", "leads", ["organisation_id", "status"])
    op.create_index("ix_leads_assigned_to", "leads", ["organisation_id", "assigned_to_id"])
    op.create_index("ix_leads_created_at", "leads", ["organisation_id", "created_at"])

    # activities table
    op.create_table(
        "activities",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organisations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("lead_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("leads.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("activity_type", sa.String(50), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("metadata", postgresql.JSONB, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_activities_lead_id", "activities", ["lead_id"])
    op.create_index("ix_activities_organisation_id", "activities", ["organisation_id"])
    op.create_index("ix_activities_created_at", "activities", ["organisation_id", "created_at"])

    # Row-Level Security
    op.execute("ALTER TABLE leads ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE activities ENABLE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY allow_all_leads ON leads USING (true) WITH CHECK (true)"
    )
    op.execute(
        "CREATE POLICY allow_all_activities ON activities USING (true) WITH CHECK (true)"
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS allow_all_activities ON activities")
    op.execute("DROP POLICY IF EXISTS allow_all_leads ON leads")
    op.drop_table("activities")
    op.drop_table("leads")
