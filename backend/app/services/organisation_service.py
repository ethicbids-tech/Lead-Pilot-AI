from __future__ import annotations

import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    AuthorizationError,
    ConflictError,
    NotFoundError,
    TenantIsolationError,
)
from app.models.membership import Membership
from app.models.organisation import Organisation
from app.models.organisation_invite import OrganisationInvite
from app.models.user import User


def _generate_slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


class OrganisationService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def _unique_slug(self, base: str) -> str:
        slug = base
        attempt = 0
        while True:
            result = await self.db.execute(
                select(Organisation).where(Organisation.slug == slug)
            )
            if not result.scalar_one_or_none():
                return slug
            attempt += 1
            slug = f"{base}-{attempt}"

    async def create_organisation(
        self,
        name: str,
        owner_user_id: str | uuid.UUID,
    ) -> Organisation:
        slug = await self._unique_slug(_generate_slug(name))
        org = Organisation(
            id=uuid.uuid4(),
            name=name,
            slug=slug,
        )
        self.db.add(org)
        await self.db.flush()

        membership = Membership(
            id=uuid.uuid4(),
            organisation_id=org.id,
            user_id=uuid.UUID(str(owner_user_id)),
            role="owner",
        )
        self.db.add(membership)
        await self.db.flush()
        return org

    async def get_organisation(
        self,
        org_id: str | uuid.UUID,
        user_id: str | uuid.UUID,
    ) -> Organisation:
        # Verify membership
        result = await self.db.execute(
            select(Membership).where(
                Membership.organisation_id == uuid.UUID(str(org_id)),
                Membership.user_id == uuid.UUID(str(user_id)),
                Membership.is_active == True,
            )
        )
        membership = result.scalar_one_or_none()
        if not membership:
            raise TenantIsolationError("You are not a member of this organisation")

        result = await self.db.execute(
            select(Organisation).where(Organisation.id == uuid.UUID(str(org_id)))
        )
        org = result.scalar_one_or_none()
        if not org:
            raise NotFoundError("Organisation not found")
        return org

    async def update_organisation(
        self,
        org_id: str | uuid.UUID,
        user_id: str | uuid.UUID,
        name: str | None = None,
        settings: dict | None = None,
    ) -> Organisation:
        result = await self.db.execute(
            select(Membership).where(
                Membership.organisation_id == uuid.UUID(str(org_id)),
                Membership.user_id == uuid.UUID(str(user_id)),
                Membership.is_active == True,
            )
        )
        membership = result.scalar_one_or_none()
        if not membership or membership.role not in ("owner", "super_admin"):
            raise AuthorizationError("Only owners can update the organisation")

        result = await self.db.execute(
            select(Organisation).where(Organisation.id == uuid.UUID(str(org_id)))
        )
        org = result.scalar_one_or_none()
        if not org:
            raise NotFoundError("Organisation not found")

        if name is not None:
            org.name = name
        if settings is not None:
            org.settings = settings
        await self.db.flush()
        return org

    async def get_user_organisations(
        self, user_id: str | uuid.UUID
    ) -> list[Organisation]:
        result = await self.db.execute(
            select(Organisation)
            .join(Membership, Membership.organisation_id == Organisation.id)
            .where(
                Membership.user_id == uuid.UUID(str(user_id)),
                Membership.is_active == True,
            )
        )
        return list(result.scalars().all())

    async def invite_member(
        self,
        org_id: str | uuid.UUID,
        inviter_user_id: str | uuid.UUID,
        email: str,
        role: str,
    ) -> OrganisationInvite:
        # Verify inviter is owner or admin
        result = await self.db.execute(
            select(Membership).where(
                Membership.organisation_id == uuid.UUID(str(org_id)),
                Membership.user_id == uuid.UUID(str(inviter_user_id)),
                Membership.is_active == True,
            )
        )
        membership = result.scalar_one_or_none()
        if not membership or membership.role not in ("owner", "super_admin", "admission_manager"):
            raise AuthorizationError("Not authorized to invite members")

        token = secrets.token_urlsafe(32)
        expires_at = datetime.now(timezone.utc) + timedelta(days=7)

        invite = OrganisationInvite(
            id=uuid.uuid4(),
            organisation_id=uuid.UUID(str(org_id)),
            email=email,
            role=role,
            token=token,
            expires_at=expires_at,
        )
        self.db.add(invite)
        await self.db.flush()
        return invite

    async def accept_invite(
        self,
        token: str,
        user_id: str | uuid.UUID,
    ) -> Membership:
        result = await self.db.execute(
            select(OrganisationInvite).where(OrganisationInvite.token == token)
        )
        invite = result.scalar_one_or_none()
        if not invite:
            raise NotFoundError("Invite not found")
        if invite.is_used:
            raise ConflictError("Invite has already been used")
        expires_at = invite.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at < datetime.now(timezone.utc):
            raise ConflictError("Invite has expired")

        # Check if membership already exists
        result = await self.db.execute(
            select(Membership).where(
                Membership.organisation_id == invite.organisation_id,
                Membership.user_id == uuid.UUID(str(user_id)),
            )
        )
        existing = result.scalar_one_or_none()
        if existing:
            raise ConflictError("Already a member of this organisation")

        membership = Membership(
            id=uuid.uuid4(),
            organisation_id=invite.organisation_id,
            user_id=uuid.UUID(str(user_id)),
            role=invite.role,
        )
        self.db.add(membership)
        invite.is_used = True
        await self.db.flush()
        return membership
