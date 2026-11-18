"""ai generations and communication templates schema

Revision ID: 004
Revises: 003
Create Date: 2026-11-17 16:35:00.000000

"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "004"
down_revision: Union[str, None] = "003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ai_generations table
    op.create_table(
        "ai_generations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organisations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("lead_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("leads.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("task_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("followup_tasks.id", ondelete="SET NULL"), nullable=True),
        sa.Column("prompt_template", sa.String(100), nullable=False),
        sa.Column("language", sa.String(10), nullable=False, server_default="en"),
        sa.Column("channel", sa.String(20), nullable=False, server_default="whatsapp"),
        sa.Column("generated_content", sa.Text, nullable=False),
        sa.Column("edited_content", sa.Text, nullable=True),
        sa.Column("is_approved", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("approved_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("provider", sa.String(50), nullable=False),
        sa.Column("model", sa.String(100), nullable=False),
        sa.Column("tokens_used", sa.Integer, nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_ai_gen_org_lead", "ai_generations", ["organisation_id", "lead_id"])
    op.create_index("ix_ai_gen_org_created", "ai_generations", ["organisation_id", "created_at"])
    op.create_index("ix_ai_gen_approved", "ai_generations", ["organisation_id", "is_approved"])

    # communication_templates table
    op.create_table(
        "communication_templates",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organisations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("category", sa.String(50), nullable=False),
        sa.Column("channel", sa.String(20), nullable=False, server_default="whatsapp"),
        sa.Column("language", sa.String(10), nullable=False, server_default="en"),
        sa.Column("template_text", sa.Text, nullable=False),
        sa.Column("variables", postgresql.JSONB, nullable=True),
        sa.Column("is_system", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_comm_templates_org", "communication_templates", ["organisation_id"])
    op.create_index("ix_comm_templates_lang_channel", "communication_templates", ["organisation_id", "language", "channel"])

    # Row-Level Security
    op.execute("ALTER TABLE ai_generations ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE communication_templates ENABLE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY allow_all_ai_generations ON ai_generations USING (true) WITH CHECK (true)"
    )
    op.execute(
        "CREATE POLICY allow_all_comm_templates ON communication_templates USING (true) WITH CHECK (true)"
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS allow_all_comm_templates ON communication_templates")
    op.execute("DROP POLICY IF EXISTS allow_all_ai_generations ON ai_generations")
    op.drop_table("communication_templates")
    op.drop_table("ai_generations")
