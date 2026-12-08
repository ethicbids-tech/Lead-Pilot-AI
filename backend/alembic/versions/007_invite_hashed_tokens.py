"""Add invited_by_id, is_revoked, org index to organisation_invites

Revision ID: 007
Revises: 006
Create Date: 2026-11-30 23:00:00.000000
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "007"
down_revision: Union[str, None] = "006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add invited_by_id — who sent this invite (nullable for backwards compat)
    op.add_column(
        "organisation_invites",
        sa.Column(
            "invited_by_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )

    # Add is_revoked — explicit revocation separate from is_used
    op.add_column(
        "organisation_invites",
        sa.Column(
            "is_revoked",
            sa.Boolean,
            nullable=False,
            server_default="false",
        ),
    )

    # Add index for fast lookups by organisation
    op.create_index(
        "ix_organisation_invites_organisation_id",
        "organisation_invites",
        ["organisation_id"],
    )

    # Add index for fast lookups by email within an org
    op.create_index(
        "ix_organisation_invites_email",
        "organisation_invites",
        ["organisation_id", "email"],
    )


def downgrade() -> None:
    op.drop_index("ix_organisation_invites_email", table_name="organisation_invites")
    op.drop_index(
        "ix_organisation_invites_organisation_id", table_name="organisation_invites"
    )
    op.drop_column("organisation_invites", "is_revoked")
    op.drop_column("organisation_invites", "invited_by_id")
