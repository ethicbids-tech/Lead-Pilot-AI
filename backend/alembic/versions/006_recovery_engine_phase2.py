"""recovery engine phase 2 schema additions

Revision ID: 006
Revises: 005
Create Date: 2026-11-18 14:15:00.000000

"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "006"
down_revision: Union[str, None] = "005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("leads", sa.Column("is_opted_out", sa.Boolean(), server_default=sa.text("false"), nullable=False))
    op.add_column("leads", sa.Column("opted_out_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("leads", sa.Column("recovery_score", sa.Integer(), server_default=sa.text("0"), nullable=False))
    op.add_column("leads", sa.Column("recovery_category", sa.String(50), nullable=True))

    op.create_index("ix_leads_is_opted_out", "leads", ["organisation_id", "is_opted_out"])
    op.create_index("ix_leads_recovery_score", "leads", ["organisation_id", "recovery_score"])
    op.create_index("ix_leads_recovery_category", "leads", ["organisation_id", "recovery_category"])


def downgrade() -> None:
    op.drop_index("ix_leads_recovery_category", table_name="leads")
    op.drop_index("ix_leads_recovery_score", table_name="leads")
    op.drop_index("ix_leads_is_opted_out", table_name="leads")

    op.drop_column("leads", "recovery_category")
    op.drop_column("leads", "recovery_score")
    op.drop_column("leads", "opted_out_at")
    op.drop_column("leads", "is_opted_out")
