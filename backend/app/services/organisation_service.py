from __future__ import annotations

import hashlib
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import PLAN_LIMITS, PLAN_PRICING_INR, settings
from app.core.exceptions import (
    AuthorizationError,
    ConflictError,
    NotFoundError,
    TenantIsolationError,
    ValidationError,
)
from app.models.ai_generation import AIGeneration
from app.models.audit_log import AuditLog
from app.models.lead import Lead
from app.models.membership import Membership
from app.models.organisation import Organisation
from app.models.organisation_invite import INVITE_ALLOWED_ROLES, OrganisationInvite
from app.models.user import User
from app.services.audit_service import AuditService


INVITE_ROLES = set(INVITE_ALLOWED_ROLES)
INVITER_ROLES = {"owner", "super_admin", "admission_manager"}


def _generate_slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def _hash_token(raw_token: str) -> str:
    """Return the SHA-256 hex digest of a raw invitation token."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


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
        settings_data: dict | None = None,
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
        if settings_data is not None:
            merged = dict(org.settings or {})
            merged.update(settings_data)
            org.settings = merged
        await self.db.flush()

        await AuditService(self.db).log(
            organisation_id=org.id,
            user_id=user_id,
            action="organisation_updated",
            resource_type="organisation",
            resource_id=org.id,
            after_state={"name": org.name, "settings": org.settings},
        )
        return org

    async def get_usage(
        self, org_id: str | uuid.UUID, user_id: str | uuid.UUID
    ) -> dict:
        org_uuid = uuid.UUID(str(org_id))
        await self._assert_org_member(org_uuid, uuid.UUID(str(user_id)))

        org_res = await self.db.execute(
            select(Organisation).where(Organisation.id == org_uuid)
        )
        org = org_res.scalar_one_or_none()
        if not org:
            raise NotFoundError("Organisation not found")

        plan = org.plan.lower()
        limits = PLAN_LIMITS.get(plan, PLAN_LIMITS["starter"])
        price = PLAN_PRICING_INR.get(plan, PLAN_PRICING_INR["starter"])

        leads_used = int(
            (
                await self.db.execute(
                    select(func.count(Lead.id)).where(
                        Lead.organisation_id == org_uuid,
                        Lead.is_active == True,
                    )
                )
            ).scalar_one()
            or 0
        )
        seats_used = int(
            (
                await self.db.execute(
                    select(func.count(Membership.id)).where(
                        Membership.organisation_id == org_uuid,
                        Membership.is_active == True,
                    )
                )
            ).scalar_one()
            or 0
        )

        now = datetime.now(timezone.utc)
        first_of_month = datetime(now.year, now.month, 1, tzinfo=timezone.utc)
        ai_used = int(
            (
                await self.db.execute(
                    select(func.count(AIGeneration.id)).where(
                        AIGeneration.organisation_id == org_uuid,
                        AIGeneration.created_at >= first_of_month,
                    )
                )
            ).scalar_one()
            or 0
        )

        return {
            "organisation_id": org.id,
            "plan": plan,
            "monthly_price_inr": price,
            "is_active": org.is_active,
            "leads_used": leads_used,
            "leads_limit": limits["leads"],
            "seats_used": seats_used,
            "seats_limit": limits["users"],
            "ai_used_this_month": ai_used,
            "ai_limit": limits["ai_gen"],
        }

    async def update_plan(
        self,
        org_id: str | uuid.UUID,
        user_id: str | uuid.UUID,
        new_plan: str,
    ) -> dict:
        org_uuid = uuid.UUID(str(org_id))
        user_uuid = uuid.UUID(str(user_id))

        mem = await self._assert_org_member(org_uuid, user_uuid)
        if mem.role not in ("owner", "super_admin"):
            raise AuthorizationError("Only organisation owners can change the subscription plan")

        target_plan = new_plan.lower().strip()
        if target_plan not in PLAN_LIMITS:
            raise ValidationError(f"Unsupported plan '{new_plan}'")

        usage = await self.get_usage(org_uuid, user_uuid)
        target_limits = PLAN_LIMITS[target_plan]

        if usage["leads_used"] > target_limits["leads"]:
            raise ConflictError(
                f"Cannot switch to {target_plan.title()} plan: {usage['leads_used']} active leads exceed limit of {target_limits['leads']}"
            )
        if usage["seats_used"] > target_limits["users"]:
            raise ConflictError(
                f"Cannot switch to {target_plan.title()} plan: {usage['seats_used']} active team seats exceed limit of {target_limits['users']}"
            )

        org_res = await self.db.execute(
            select(Organisation).where(Organisation.id == org_uuid)
        )
        org = org_res.scalar_one()
        old_plan = org.plan
        org.plan = target_plan
        await self.db.flush()

        await AuditService(self.db).log(
            organisation_id=org_uuid,
            user_id=user_uuid,
            action="plan_changed",
            resource_type="organisation",
            resource_id=org_uuid,
            before_state={"plan": old_plan},
            after_state={"plan": target_plan},
        )
        return await self.get_usage(org_uuid, user_uuid)

    async def export_organisation_data(
        self, org_id: str | uuid.UUID, user_id: str | uuid.UUID
    ) -> dict:
        org_uuid = uuid.UUID(str(org_id))
        mem = await self._assert_org_member(org_uuid, uuid.UUID(str(user_id)))
        if mem.role not in ("owner", "super_admin", "admission_manager", "auditor"):
            raise AuthorizationError("Only owners, managers, or auditors can export organisation data")

        org_res = await self.db.execute(
            select(Organisation).where(Organisation.id == org_uuid)
        )
        org = org_res.scalar_one_or_none()
        if not org:
            raise NotFoundError("Organisation not found")

        leads_res = await self.db.execute(
            select(Lead).where(Lead.organisation_id == org_uuid).order_by(Lead.created_at.desc())
        )
        leads = list(leads_res.scalars().all())

        audit_res = await self.db.execute(
            select(AuditLog)
            .where(AuditLog.organisation_id == org_uuid)
            .order_by(AuditLog.created_at.desc())
            .limit(200)
        )
        audits = list(audit_res.scalars().all())

        return {
            "organisation": {
                "id": str(org.id),
                "name": org.name,
                "slug": org.slug,
                "plan": org.plan,
                "settings": org.settings,
            },
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "leads": [
                {
                    "id": str(l.id),
                    "first_name": l.first_name,
                    "last_name": l.last_name or "",
                    "phone": l.phone,
                    "email": l.email or "",
                    "course_of_interest": l.course_of_interest or "",
                    "source": l.source,
                    "status": l.status,
                    "priority": l.priority,
                    "score": l.score,
                    "is_opted_out": bool(getattr(l, "is_opted_out", False)),
                    "created_at": l.created_at.isoformat() if l.created_at else "",
                }
                for l in leads
            ],
            "audit_logs": [
                {
                    "id": str(a.id),
                    "action": a.action,
                    "resource_type": a.resource_type,
                    "user_id": str(a.user_id) if a.user_id else None,
                    "created_at": a.created_at.isoformat() if a.created_at else "",
                }
                for a in audits
            ],
        }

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

    async def get_organisation_members(
        self,
        org_id: str | uuid.UUID,
        user_id: str | uuid.UUID,
    ) -> list[dict]:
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
            select(Membership, User)
            .join(User, User.id == Membership.user_id)
            .where(Membership.organisation_id == uuid.UUID(str(org_id)))
            .order_by(Membership.created_at.asc())
        )
        members = []
        for mem, u in result.all():
            members.append({
                "id": mem.id,
                "user_id": u.id,
                "role": mem.role,
                "is_active": mem.is_active,
                "created_at": mem.created_at,
                "user_email": u.email,
                "user_name": u.full_name,
            })
        return members

    async def _count_active_owners(self, org_uuid: uuid.UUID) -> int:
        res = await self.db.execute(
            select(func.count(Membership.id)).where(
                Membership.organisation_id == org_uuid,
                Membership.role == "owner",
                Membership.is_active == True,
            )
        )
        return int(res.scalar_one() or 0)

    async def update_member(
        self,
        org_id: str | uuid.UUID,
        member_id: str | uuid.UUID,
        actor_user_id: str | uuid.UUID,
        role: str | None = None,
        is_active: bool | None = None,
    ) -> dict:
        org_uuid = uuid.UUID(str(org_id))
        actor_uuid = uuid.UUID(str(actor_user_id))
        member_uuid = uuid.UUID(str(member_id))

        actor_membership = await self._assert_inviter_permission(org_uuid, actor_uuid)

        res = await self.db.execute(
            select(Membership, User)
            .join(User, User.id == Membership.user_id)
            .where(
                Membership.id == member_uuid,
                Membership.organisation_id == org_uuid,
            )
        )
        row = res.first()
        if not row:
            raise NotFoundError("Member not found in this organisation")
        target_mem, target_user = row

        if actor_membership.role == "admission_manager":
            if target_mem.role in ("owner", "super_admin"):
                raise AuthorizationError("Admission managers cannot modify an owner")
            if role in ("owner", "super_admin"):
                raise AuthorizationError("Admission managers cannot promote a member to owner")

        if role == "super_admin":
            raise AuthorizationError("Cannot assign super_admin role")

        was_active_owner = target_mem.role == "owner" and target_mem.is_active
        will_lose_owner = (role is not None and role != "owner") or (is_active is False)
        if was_active_owner and will_lose_owner:
            if await self._count_active_owners(org_uuid) <= 1:
                raise ConflictError("Cannot demote or deactivate the last organisation owner")

        before_state = {"role": target_mem.role, "is_active": target_mem.is_active}
        if role is not None:
            target_mem.role = role
        if is_active is not None:
            target_mem.is_active = is_active
        await self.db.flush()

        await AuditService(self.db).log(
            organisation_id=org_uuid,
            user_id=actor_uuid,
            action="member_updated",
            resource_type="membership",
            resource_id=target_mem.id,
            before_state=before_state,
            after_state={"role": target_mem.role, "is_active": target_mem.is_active},
        )

        return {
            "id": target_mem.id,
            "user_id": target_user.id,
            "role": target_mem.role,
            "is_active": target_mem.is_active,
            "created_at": target_mem.created_at,
            "user_email": target_user.email,
            "user_name": target_user.full_name,
        }

    async def remove_member(
        self,
        org_id: str | uuid.UUID,
        member_id: str | uuid.UUID,
        actor_user_id: str | uuid.UUID,
    ) -> None:
        org_uuid = uuid.UUID(str(org_id))
        actor_uuid = uuid.UUID(str(actor_user_id))
        member_uuid = uuid.UUID(str(member_id))

        actor_membership = await self._assert_inviter_permission(org_uuid, actor_uuid)

        res = await self.db.execute(
            select(Membership).where(
                Membership.id == member_uuid,
                Membership.organisation_id == org_uuid,
            )
        )
        target_mem = res.scalar_one_or_none()
        if not target_mem:
            raise NotFoundError("Member not found in this organisation")

        if actor_membership.role == "admission_manager" and target_mem.role in ("owner", "super_admin"):
            raise AuthorizationError("Admission managers cannot remove an owner")

        if target_mem.role == "owner" and target_mem.is_active:
            if await self._count_active_owners(org_uuid) <= 1:
                raise ConflictError("Cannot remove the last organisation owner")

        await AuditService(self.db).log(
            organisation_id=org_uuid,
            user_id=actor_uuid,
            action="member_removed",
            resource_type="membership",
            resource_id=target_mem.id,
            before_state={"user_id": str(target_mem.user_id), "role": target_mem.role},
        )
        await self.db.delete(target_mem)
        await self.db.flush()

    # -------------------------------------------------------------------------
    # Invitation management
    # -------------------------------------------------------------------------

    async def _assert_inviter_permission(
        self, org_id: uuid.UUID, inviter_user_id: uuid.UUID
    ) -> Membership:
        """Raise AuthorizationError if user cannot invite/manage members in this org."""
        result = await self.db.execute(
            select(Membership).where(
                Membership.organisation_id == org_id,
                Membership.user_id == inviter_user_id,
                Membership.is_active == True,
            )
        )
        membership = result.scalar_one_or_none()
        if not membership or membership.role not in INVITER_ROLES:
            raise AuthorizationError("Not authorized to manage members or invitations")
        return membership

    async def _assert_seat_limit(self, org_uuid: uuid.UUID) -> None:
        org_res = await self.db.execute(
            select(Organisation).where(Organisation.id == org_uuid)
        )
        org = org_res.scalar_one_or_none()
        if not org:
            raise NotFoundError("Organisation not found")
        plan = org.plan.lower()
        seat_limit = PLAN_LIMITS.get(plan, PLAN_LIMITS["starter"])["users"]
        active_seats = int(
            (
                await self.db.execute(
                    select(func.count(Membership.id)).where(
                        Membership.organisation_id == org_uuid,
                        Membership.is_active == True,
                    )
                )
            ).scalar_one()
            or 0
        )
        if active_seats >= seat_limit:
            raise ConflictError(
                f"Team seat limit of {seat_limit} reached for your '{plan.title()}' plan. Please upgrade to add more members."
            )

    async def _assert_org_member(
        self, org_id: uuid.UUID, user_id: uuid.UUID
    ) -> Membership:
        result = await self.db.execute(
            select(Membership).where(
                Membership.organisation_id == org_id,
                Membership.user_id == user_id,
                Membership.is_active == True,
            )
        )
        m = result.scalar_one_or_none()
        if not m:
            raise TenantIsolationError("You are not a member of this organisation")
        return m

    async def invite_member(
        self,
        org_id: str | uuid.UUID,
        inviter_user_id: str | uuid.UUID,
        email: str,
        role: str,
        delivery_operation: str = "send",
    ) -> tuple[OrganisationInvite, str]:
        """
        Create an invitation.

        Returns (invite_record, raw_token).
        The raw_token must be sent to the invitee; it is NEVER stored.
        The database stores only SHA-256(raw_token).
        """
        org_uuid = uuid.UUID(str(org_id))
        inviter_uuid = uuid.UUID(str(inviter_user_id))

        await self._assert_inviter_permission(org_uuid, inviter_uuid)
        await self._assert_seat_limit(org_uuid)

        if role not in INVITE_ROLES:
            raise ValidationError(
                f"Invalid role '{role}'. Allowed: {', '.join(sorted(INVITE_ROLES))}"
            )

        normalized_email = email.lower().strip()

        existing_member_res = await self.db.execute(
            select(Membership)
            .join(User, User.id == Membership.user_id)
            .where(
                Membership.organisation_id == org_uuid,
                User.email == normalized_email,
                Membership.is_active == True,
            )
        )
        if existing_member_res.scalar_one_or_none():
            raise ConflictError("User is already an active member of this organisation")

        result = await self.db.execute(
            select(OrganisationInvite).where(
                OrganisationInvite.organisation_id == org_uuid,
                OrganisationInvite.email == normalized_email,
                OrganisationInvite.is_used == False,
                OrganisationInvite.is_revoked == False,
                OrganisationInvite.expires_at > datetime.now(timezone.utc),
            )
        )
        for existing in result.scalars().all():
            existing.is_revoked = True
        await self.db.flush()

        raw_token = secrets.token_urlsafe(32)
        token_hash = _hash_token(raw_token)
        expires_at = datetime.now(timezone.utc) + timedelta(
            days=settings.INVITE_EXPIRE_DAYS
        )

        invite = OrganisationInvite(
            id=uuid.uuid4(),
            organisation_id=org_uuid,
            invited_by_id=inviter_uuid,
            email=normalized_email,
            role=role,
            token=token_hash,
            delivery_idempotency_key=f"invite-{delivery_operation}-{uuid.uuid4()}",
            expires_at=expires_at,
        )
        self.db.add(invite)
        await self.db.flush()

        await AuditService(self.db).log(
            organisation_id=org_uuid,
            user_id=inviter_uuid,
            action="invite_created",
            resource_type="organisation_invite",
            resource_id=invite.id,
            after_state={"email": invite.email, "role": invite.role},
        )
        return invite, raw_token

    async def mark_invite_delivery(
        self,
        invite_id: uuid.UUID,
        delivered: bool,
        error_detail: str | None = None,
    ) -> None:
        """Persist email delivery outcome on the invitation record."""
        res = await self.db.execute(
            select(OrganisationInvite).where(OrganisationInvite.id == invite_id)
        )
        invite = res.scalar_one_or_none()
        if invite:
            invite.delivery_status = "sent" if delivered else "failed"
            invite.delivery_error = None if delivered else (error_detail or "Delivery failed")[:500]
            await self.db.flush()

    async def accept_invite(
        self,
        token: str,
        user_id: str | uuid.UUID,
    ) -> Membership:
        """Accept an invitation by raw token. Hashes the token before DB lookup."""
        token_hash = _hash_token(token)

        result = await self.db.execute(
            select(OrganisationInvite).where(OrganisationInvite.token == token_hash)
        )
        invite = result.scalar_one_or_none()
        if not invite:
            raise NotFoundError("Invite not found or already used")
        if invite.is_revoked:
            raise ConflictError("This invitation has been revoked")
        if invite.is_used:
            raise ConflictError("Invite has already been used")
        expires_at = invite.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at < datetime.now(timezone.utc):
            raise ConflictError("Invite has expired")

        result = await self.db.execute(
            select(Membership).where(
                Membership.organisation_id == invite.organisation_id,
                Membership.user_id == uuid.UUID(str(user_id)),
            )
        )
        existing = result.scalar_one_or_none()
        if existing:
            raise ConflictError("Already a member of this organisation")

        await self._assert_seat_limit(invite.organisation_id)

        membership = Membership(
            id=uuid.uuid4(),
            organisation_id=invite.organisation_id,
            user_id=uuid.UUID(str(user_id)),
            role=invite.role,
        )
        self.db.add(membership)
        invite.is_used = True
        await self.db.flush()

        await AuditService(self.db).log(
            organisation_id=invite.organisation_id,
            user_id=user_id,
            action="invite_accepted",
            resource_type="organisation_invite",
            resource_id=invite.id,
            after_state={"email": invite.email, "role": invite.role},
        )
        if invite.invited_by_id:
            from app.services.notification_service import NotificationService

            await NotificationService(self.db).create_notification(
                organisation_id=invite.organisation_id,
                user_id=invite.invited_by_id,
                notification_type="invitation",
                title="Invitation Accepted",
                message=f"{invite.email} has accepted your invitation and joined as {invite.role}.",
                dedupe_key=f"invite_accepted:{invite.id}",
                resource_type="organisation_invite",
                resource_id=invite.id,
            )
        return membership

    async def list_invites(
        self,
        org_id: str | uuid.UUID,
        user_id: str | uuid.UUID,
        include_used: bool = False,
        include_revoked: bool = False,
    ) -> list[OrganisationInvite]:
        """List invitations for an organisation. Only members can list."""
        org_uuid = uuid.UUID(str(org_id))
        user_uuid = uuid.UUID(str(user_id))
        await self._assert_org_member(org_uuid, user_uuid)

        query = select(OrganisationInvite).where(
            OrganisationInvite.organisation_id == org_uuid,
        )
        if not include_used:
            query = query.where(OrganisationInvite.is_used == False)
        if not include_revoked:
            query = query.where(OrganisationInvite.is_revoked == False)

        query = query.order_by(OrganisationInvite.created_at.desc())
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def revoke_invite(
        self,
        org_id: str | uuid.UUID,
        invite_id: str | uuid.UUID,
        user_id: str | uuid.UUID,
    ) -> OrganisationInvite:
        """Revoke a pending invitation. Only org admins/managers can revoke."""
        org_uuid = uuid.UUID(str(org_id))
        user_uuid = uuid.UUID(str(user_id))
        await self._assert_inviter_permission(org_uuid, user_uuid)

        result = await self.db.execute(
            select(OrganisationInvite).where(
                OrganisationInvite.id == uuid.UUID(str(invite_id)),
                OrganisationInvite.organisation_id == org_uuid,
            )
        )
        invite = result.scalar_one_or_none()
        if not invite:
            raise NotFoundError("Invite not found")
        if invite.is_used:
            raise ConflictError("Invite has already been accepted and cannot be revoked")
        if invite.is_revoked:
            raise ConflictError("Invite is already revoked")

        invite.is_revoked = True
        await self.db.flush()

        await AuditService(self.db).log(
            organisation_id=org_uuid,
            user_id=user_uuid,
            action="invite_revoked",
            resource_type="organisation_invite",
            resource_id=invite.id,
            before_state={"is_revoked": False},
            after_state={"is_revoked": True, "email": invite.email},
        )
        return invite

    async def resend_invite(
        self,
        org_id: str | uuid.UUID,
        invite_id: str | uuid.UUID,
        user_id: str | uuid.UUID,
    ) -> tuple[OrganisationInvite, str]:
        """
        Revoke existing invite and issue a new token (token rotation).
        Returns (new_invite, raw_token).
        """
        org_uuid = uuid.UUID(str(org_id))
        user_uuid = uuid.UUID(str(user_id))
        await self._assert_inviter_permission(org_uuid, user_uuid)

        result = await self.db.execute(
            select(OrganisationInvite).where(
                OrganisationInvite.id == uuid.UUID(str(invite_id)),
                OrganisationInvite.organisation_id == org_uuid,
            )
        )
        old_invite = result.scalar_one_or_none()
        if not old_invite:
            raise NotFoundError("Invite not found")
        if old_invite.is_used:
            raise ConflictError("Invite has already been accepted")

        old_invite.is_revoked = True
        await self.db.flush()

        await AuditService(self.db).log(
            organisation_id=org_uuid,
            user_id=user_uuid,
            action="invite_resent",
            resource_type="organisation_invite",
            resource_id=old_invite.id,
            before_state={"old_invite_id": str(old_invite.id), "email": old_invite.email},
            after_state={"is_revoked": True},
        )

        return await self.invite_member(
            org_id=org_uuid,
            inviter_user_id=user_uuid,
            email=old_invite.email,
            role=old_invite.role,
            delivery_operation="resend",
        )

    async def get_invite_by_raw_token(self, raw_token: str) -> OrganisationInvite:
        """Look up an invite by raw token (hashes it first). Used for the accept page preview."""
        token_hash = _hash_token(raw_token)
        result = await self.db.execute(
            select(OrganisationInvite).where(OrganisationInvite.token == token_hash)
        )
        invite = result.scalar_one_or_none()
        if not invite:
            raise NotFoundError("Invite not found")
        return invite
