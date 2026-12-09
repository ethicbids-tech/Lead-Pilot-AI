"""Add delivery_idempotency_key to organisation_invites

Revision ID: 010
Revises: 009
Create Date: 2026-12-08 14:40:00.000000
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "010"
down_revision: Union[str, None] = "009"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "organisation_invites",
        sa.Column("delivery_idempotency_key", sa.String(128), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("organisation_invites", "delivery_idempotency_key")
