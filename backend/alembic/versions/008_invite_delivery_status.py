"""Add delivery_status and delivery_error to organisation_invites

Revision ID: 008
Revises: 007
Create Date: 2026-12-08 10:00:00.000000
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "008"
down_revision: Union[str, None] = "007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "organisation_invites",
        sa.Column(
            "delivery_status",
            sa.String(20),
            nullable=False,
            server_default="pending",
        ),
    )
    op.add_column(
        "organisation_invites",
        sa.Column("delivery_error", sa.Text, nullable=True),
    )


def downgrade() -> None:
    op.drop_column("organisation_invites", "delivery_error")
    op.drop_column("organisation_invites", "delivery_status")
