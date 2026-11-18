"""recovery intelligence schema additions

Revision ID: 005
Revises: 004
Create Date: 2026-11-17 17:00:00.000000

"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "005"
down_revision: Union[str, None] = "004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("leads", sa.Column("last_contacted_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("leads", sa.Column("recovery_status", sa.String(50), nullable=True))
    op.create_index("ix_leads_last_contacted_at", "leads", ["organisation_id", "last_contacted_at"])
    op.create_index("ix_leads_recovery_status", "leads", ["organisation_id", "recovery_status"])

    op.add_column("followup_tasks", sa.Column("is_recovery", sa.Boolean(), server_default=sa.text("false"), nullable=False))
    op.create_index("ix_followup_tasks_is_recovery", "followup_tasks", ["organisation_id", "is_recovery"])


def downgrade() -> None:
    op.drop_index("ix_followup_tasks_is_recovery", table_name="followup_tasks")
    op.drop_column("followup_tasks", "is_recovery")

    op.drop_index("ix_leads_recovery_status", table_name="leads")
    op.drop_index("ix_leads_last_contacted_at", table_name="leads")
    op.drop_column("leads", "recovery_status")
    op.drop_column("leads", "last_contacted_at")
