from __future__ import annotations

import csv
import io
import logging
from datetime import datetime, timezone
from typing import Annotated, Any, cast
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.dependencies import CurrentUser, get_current_user, get_db
from app.core.config import settings
from app.core.email import EmailDeliveryError, get_email_provider
from app.core.exceptions import (
    AuthorizationError,
    ConflictError,
    NotFoundError,
    TenantIsolationError,
    ValidationError,
)
from app.models.organisation import Organisation
from app.models.user import User
from app.schemas.membership import (
    AcceptInviteRequest,
    AcceptInviteResponse,
    InviteCreateResponse,
    InviteRequest,
    InviteResponse,
    MembershipResponse,
    UpdateMemberRequest,
)
from app.schemas.organisation import (
    CreateOrganisationRequest,
    OrganisationResponse,
    OrganisationUsageResponse,
    UpdateOrganisationRequest,
    UpdatePlanRequest,
)
from app.services.organisation_service import OrganisationService

router = APIRouter(prefix="/organisations", tags=["organisations"])
logger = logging.getLogger(__name__)


async def _dispatch_invite_email(
    db: AsyncSession,
    inviter_id: UUID | None,
    org_id: UUID,
    to_email: str,
    role: str,
    accept_url: str,
    idempotency_key: str | None = None,
) -> tuple[bool, str | None]:
    """Send invitation email via configured provider. Returns (delivered, error_message)."""
    try:
        inviter_name = "A team member"
        if inviter_id:
            res = await db.execute(select(User).where(User.id == inviter_id))
            inviter = res.scalar_one_or_none()
            if inviter:
                inviter_name = inviter.full_name

        res_org = await db.execute(select(Organisation).where(Organisation.id == org_id))
        org = res_org.scalar_one_or_none()
        org_name = org.name if org else "your organisation"

        provider = get_email_provider()
        sent = await provider.send_invitation(
            to_email=to_email,
            inviter_name=inviter_name,
            org_name=org_name,
            role=role,
            accept_url=accept_url,
            idempotency_key=idempotency_key,
        )
        return sent, None if sent else "Provider did not confirm delivery"
    except EmailDeliveryError as exc:
        logger.error("Email delivery failed to %s: %s", to_email, exc)
        return False, str(exc)
    except Exception as exc:
        logger.error("Unexpected email dispatch error to %s: %s", to_email, exc)
        return False, type(exc).__name__


# ---------------------------------------------------------------------------
# Organisation CRUD
# ---------------------------------------------------------------------------


@router.post("", response_model=OrganisationResponse, status_code=status.HTTP_201_CREATED)
async def create_organisation(
    body: CreateOrganisationRequest,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OrganisationResponse:
    svc = OrganisationService(db)
    try:
        org = await svc.create_organisation(name=body.name, owner_user_id=current_user.id)
        await db.commit()
        await db.refresh(org)
        return cast(OrganisationResponse, OrganisationResponse.model_validate(org))
    except ConflictError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


# /me must come BEFORE /{org_id} to avoid FastAPI treating "me" as a UUID
@router.get("", response_model=list[OrganisationResponse])
@router.get("/me", response_model=list[OrganisationResponse])
async def list_organisations(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[OrganisationResponse]:
    svc = OrganisationService(db)
    orgs = await svc.get_user_organisations(user_id=current_user.id)
    return [OrganisationResponse.model_validate(o) for o in orgs]


@router.get("/{org_id}/members", response_model=list[MembershipResponse])
async def get_organisation_members(
    org_id: UUID,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[MembershipResponse]:
    svc = OrganisationService(db)
    try:
        members = await svc.get_organisation_members(org_id=org_id, user_id=current_user.id)
        return [MembershipResponse.model_validate(m) for m in members]
    except (TenantIsolationError, AuthorizationError) as e:
        raise HTTPException(status_code=403, detail=e.detail)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=e.detail)


@router.patch("/{org_id}/members/{member_id}", response_model=MembershipResponse)
async def update_organisation_member(
    org_id: UUID,
    member_id: UUID,
    body: UpdateMemberRequest,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MembershipResponse:
    svc = OrganisationService(db)
    try:
        member = await svc.update_member(
            org_id=org_id,
            member_id=member_id,
            actor_user_id=current_user.id,
            role=body.role,
            is_active=body.is_active,
        )
        await db.commit()
        return cast(MembershipResponse, MembershipResponse.model_validate(member))
    except (TenantIsolationError, AuthorizationError) as e:
        raise HTTPException(status_code=403, detail=e.detail)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=e.detail)
    except ConflictError as e:
        raise HTTPException(status_code=409, detail=e.detail)


@router.delete("/{org_id}/members/{member_id}", status_code=status.HTTP_200_OK)
async def remove_organisation_member(
    org_id: UUID,
    member_id: UUID,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, str]:
    svc = OrganisationService(db)
    try:
        await svc.remove_member(
            org_id=org_id,
            member_id=member_id,
            actor_user_id=current_user.id,
        )
        await db.commit()
        return {"message": "Member removed successfully"}
    except (TenantIsolationError, AuthorizationError) as e:
        raise HTTPException(status_code=403, detail=e.detail)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=e.detail)
    except ConflictError as e:
        raise HTTPException(status_code=409, detail=e.detail)


@router.get("/{org_id}", response_model=OrganisationResponse)
async def get_organisation(
    org_id: UUID,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OrganisationResponse:
    svc = OrganisationService(db)
    try:
        org = await svc.get_organisation(org_id=org_id, user_id=current_user.id)
        return cast(OrganisationResponse, OrganisationResponse.model_validate(org))
    except (TenantIsolationError, AuthorizationError) as e:
        raise HTTPException(status_code=403, detail=e.detail)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=e.detail)


@router.patch("/{org_id}", response_model=OrganisationResponse)
async def update_organisation(
    org_id: UUID,
    body: UpdateOrganisationRequest,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OrganisationResponse:
    svc = OrganisationService(db)
    try:
        org = await svc.update_organisation(
            org_id=org_id,
            user_id=current_user.id,
            name=body.name,
            settings_data=body.settings,
        )
        await db.commit()
        await db.refresh(org)
        return cast(OrganisationResponse, OrganisationResponse.model_validate(org))
    except (TenantIsolationError, AuthorizationError) as e:
        raise HTTPException(status_code=403, detail=e.detail)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=e.detail)


@router.get("/{org_id}/usage", response_model=OrganisationUsageResponse)
async def get_organisation_usage(
    org_id: UUID,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OrganisationUsageResponse:
    svc = OrganisationService(db)
    try:
        usage = await svc.get_usage(org_id=org_id, user_id=current_user.id)
        return cast(OrganisationUsageResponse, OrganisationUsageResponse.model_validate(usage))
    except (TenantIsolationError, AuthorizationError) as e:
        raise HTTPException(status_code=403, detail=e.detail)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=e.detail)


@router.patch("/{org_id}/plan", response_model=OrganisationUsageResponse)
async def update_organisation_plan(
    org_id: UUID,
    body: UpdatePlanRequest,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OrganisationUsageResponse:
    svc = OrganisationService(db)
    try:
        usage = await svc.update_plan(
            org_id=org_id, user_id=current_user.id, new_plan=body.plan
        )
        await db.commit()
        return cast(OrganisationUsageResponse, OrganisationUsageResponse.model_validate(usage))
    except (TenantIsolationError, AuthorizationError) as e:
        raise HTTPException(status_code=403, detail=e.detail)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=e.detail)
    except ConflictError as e:
        raise HTTPException(status_code=409, detail=e.detail)


def _sanitize_csv_cell(val: object) -> str:
    """Prevent CSV formula injection (Excel/Sheets DDE/formula execution)."""
    s = "" if val is None else str(val)
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + s
    return s


@router.get("/{org_id}/export", response_model=None)
async def export_organisation_data(
    org_id: UUID,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    format: str = Query("json", pattern="^(json|csv)$"),
) -> dict[str, Any] | StreamingResponse:
    svc = OrganisationService(db)
    try:
        data = await svc.export_organisation_data(org_id=org_id, user_id=current_user.id)
        if format == "json":
            return data

        buf = io.StringIO()
        writer = csv.writer(buf)
        headers = [
            "id",
            "first_name",
            "last_name",
            "phone",
            "email",
            "course_of_interest",
            "source",
            "status",
            "priority",
            "score",
            "is_opted_out",
            "created_at",
        ]
        writer.writerow(headers)
        for lead in data["leads"]:
            writer.writerow([_sanitize_csv_cell(lead.get(h, "")) for h in headers])

        buf.seek(0)
        return StreamingResponse(
            iter([buf.getvalue()]),
            media_type="text/csv",
            headers={
                "Content-Disposition": f'attachment; filename="leadpilot-export-{org_id}.csv"'
            },
        )
    except (TenantIsolationError, AuthorizationError) as e:
        raise HTTPException(status_code=403, detail=e.detail)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=e.detail)


# ---------------------------------------------------------------------------
# Invitation management
# ---------------------------------------------------------------------------


@router.post(
    "/{org_id}/invites",
    response_model=InviteCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
async def invite_member(
    request: Request,
    org_id: UUID,
    body: InviteRequest,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> InviteCreateResponse:
    """Create an invitation for the given email address."""
    svc = OrganisationService(db)
    try:
        invite, raw_token = await svc.invite_member(
            org_id=org_id,
            inviter_user_id=current_user.id,
            email=body.email,
            role=body.role,
        )
        await db.commit()

        accept_url = f"{settings.FRONTEND_URL}/invite/accept?token={raw_token}"
        email_sent, delivery_err = await _dispatch_invite_email(
            db=db,
            inviter_id=invite.invited_by_id,
            org_id=invite.organisation_id,
            to_email=invite.email,
            role=invite.role,
            accept_url=accept_url,
            idempotency_key=invite.delivery_idempotency_key,
        )
        await svc.mark_invite_delivery(invite.id, email_sent, delivery_err)
        await db.commit()

        msg = (
            "Invitation created and email sent"
            if email_sent
            else "Invitation created, but email delivery could not be confirmed"
        )
        return InviteCreateResponse(
            id=invite.id,
            email=invite.email,
            role=invite.role,
            expires_at=invite.expires_at,
            accept_url=accept_url,
            email_sent=email_sent,
            message=msg,
        )
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=e.detail)
    except AuthorizationError as e:
        raise HTTPException(status_code=403, detail=e.detail)
    except ConflictError as e:
        raise HTTPException(status_code=409, detail=e.detail)


@router.post("/{org_id}/invite", status_code=status.HTTP_201_CREATED, include_in_schema=False)
async def invite_member_legacy(
    request: Request,
    org_id: UUID,
    body: InviteRequest,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    res = await invite_member(request, org_id, body, current_user, db)
    raw_token = res.accept_url.split("token=")[-1]
    return {
        "id": str(res.id),
        "token": raw_token,
        "email": res.email,
        "role": res.role,
        "accept_url": res.accept_url,
        "email_sent": res.email_sent,
    }


@router.get("/{org_id}/invites", response_model=list[InviteResponse])
async def list_invites(
    org_id: UUID,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    include_used: bool = False,
    include_revoked: bool = False,
) -> list[InviteResponse]:
    """List pending invitations for an organisation. Only members can view."""
    svc = OrganisationService(db)
    try:
        invites = await svc.list_invites(
            org_id=org_id,
            user_id=current_user.id,
            include_used=include_used,
            include_revoked=include_revoked,
        )
        return [InviteResponse.model_validate(i) for i in invites]
    except (TenantIsolationError, AuthorizationError) as e:
        raise HTTPException(status_code=403, detail=e.detail)


@router.delete(
    "/{org_id}/invites/{invite_id}",
    status_code=status.HTTP_200_OK,
)
async def revoke_invite(
    org_id: UUID,
    invite_id: UUID,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, str]:
    """Revoke a pending invitation. Only org admins/managers can revoke."""
    svc = OrganisationService(db)
    try:
        invite = await svc.revoke_invite(
            org_id=org_id,
            invite_id=invite_id,
            user_id=current_user.id,
        )
        await db.commit()
        return {"message": "Invitation revoked", "invite_id": str(invite.id)}
    except AuthorizationError as e:
        raise HTTPException(status_code=403, detail=e.detail)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=e.detail)
    except ConflictError as e:
        raise HTTPException(status_code=409, detail=e.detail)


@router.post(
    "/{org_id}/invites/{invite_id}/resend",
    response_model=InviteCreateResponse,
    status_code=status.HTTP_200_OK,
)
async def resend_invite(
    request: Request,
    org_id: UUID,
    invite_id: UUID,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> InviteCreateResponse:
    """Revoke the existing invite token and issue a new one (token rotation)."""
    svc = OrganisationService(db)
    try:
        new_invite, raw_token = await svc.resend_invite(
            org_id=org_id,
            invite_id=invite_id,
            user_id=current_user.id,
        )
        await db.commit()

        accept_url = f"{settings.FRONTEND_URL}/invite/accept?token={raw_token}"
        email_sent, delivery_err = await _dispatch_invite_email(
            db=db,
            inviter_id=new_invite.invited_by_id,
            org_id=new_invite.organisation_id,
            to_email=new_invite.email,
            role=new_invite.role,
            accept_url=accept_url,
            idempotency_key=new_invite.delivery_idempotency_key,
        )
        await svc.mark_invite_delivery(new_invite.id, email_sent, delivery_err)
        await db.commit()

        msg = (
            "Invitation resent with new token"
            if email_sent
            else "Invitation rotated, but email delivery could not be confirmed"
        )
        return InviteCreateResponse(
            id=new_invite.id,
            email=new_invite.email,
            role=new_invite.role,
            expires_at=new_invite.expires_at,
            accept_url=accept_url,
            email_sent=email_sent,
            message=msg,
        )
    except AuthorizationError as e:
        raise HTTPException(status_code=403, detail=e.detail)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=e.detail)
    except ConflictError as e:
        raise HTTPException(status_code=409, detail=e.detail)


# ---------------------------------------------------------------------------
# Invite acceptance (token-based)
# ---------------------------------------------------------------------------


@router.get("/invites/preview", status_code=status.HTTP_200_OK)
async def preview_invite(
    token: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, str]:
    """Preview invitation details by raw token without consuming it."""
    svc = OrganisationService(db)
    try:
        invite = await svc.get_invite_by_raw_token(token)
        if invite.is_used or invite.is_revoked:
            raise HTTPException(status_code=410, detail="This invitation is no longer valid")
        exp = invite.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        if exp < datetime.now(timezone.utc):
            raise HTTPException(status_code=410, detail="This invitation has expired")

        result = await db.execute(
            select(Organisation).where(Organisation.id == invite.organisation_id)
        )
        org = result.scalar_one_or_none()

        return {
            "email": invite.email,
            "role": invite.role,
            "organisation_name": org.name if org else "Unknown",
            "expires_at": invite.expires_at.isoformat(),
        }
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Invitation not found")


@router.post("/invites/accept", status_code=status.HTTP_200_OK)
@router.post("/{org_id}/accept-invite", status_code=status.HTTP_200_OK, include_in_schema=False)
async def accept_invite(
    body: AcceptInviteRequest,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    org_id: UUID | None = None,
) -> AcceptInviteResponse:
    """Accept an invitation using the raw token from the email link."""
    svc = OrganisationService(db)
    try:
        membership = await svc.accept_invite(token=body.token, user_id=current_user.id)
        await db.commit()
        return AcceptInviteResponse(
            message="Successfully joined the organisation",
            role=membership.role,
            organisation_id=membership.organisation_id,
        )
    except (NotFoundError, ConflictError) as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)
