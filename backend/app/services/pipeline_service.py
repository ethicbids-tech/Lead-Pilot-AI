from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    NotFoundError,
    TenantIsolationError,
    ValidationError,
)
from app.models.lead import Lead
from app.schemas.lead import LeadResponse
from app.schemas.pipeline import (
    PIPELINE_STAGES_ORDER,
    PipelineBoardResponse,
    StageColumn,
    StageTransitionRequest,
)
from app.services.activity_service import ActivityService


class PipelineService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.activity_service = ActivityService(db)

    async def transition_stage(
        self,
        organisation_id: uuid.UUID,
        user_id: uuid.UUID,
        user_role: str,
        request: StageTransitionRequest,
    ) -> Lead:
        if request.to_stage not in PIPELINE_STAGES_ORDER:
            raise ValidationError(
                f"Invalid stage '{request.to_stage}'. Must be one of: {', '.join(PIPELINE_STAGES_ORDER)}"
            )

        # Drop stage mandatory reason check
        if request.to_stage in ("Lost", "Not Interested") and not request.reason:
            raise ValidationError(
                f"A specific reason is required when moving a lead to '{request.to_stage}'"
            )

        lead_res = await self.db.execute(select(Lead).where(Lead.id == request.lead_id))
        lead = lead_res.scalar_one_or_none()
        if not lead:
            raise NotFoundError("Lead not found")

        # Tenant isolation
        if lead.organisation_id != organisation_id:
            raise TenantIsolationError("Access denied: Lead belongs to another organisation")

        # Role scoping: counsellor can only move assigned leads
        if user_role == "counsellor" and lead.assigned_to_id != user_id:
            raise TenantIsolationError("Counsellor can only transition assigned leads")

        old_stage = lead.status
        lead.status = request.to_stage

        # Append note if provided
        if request.notes:
            existing_notes = lead.notes or ""
            lead.notes = f"{existing_notes}\n[{request.to_stage}]: {request.notes}".strip()

        # Log activity
        desc = f"Stage changed from '{old_stage}' → '{request.to_stage}'"
        if request.reason:
            desc += f" (Reason: {request.reason})"
        if request.notes:
            desc += f" — Note: {request.notes}"

        await self.activity_service.log_activity(
            organisation_id=organisation_id,
            lead_id=lead.id,
            activity_type="stage_transition",
            title=f"Pipeline Stage: {request.to_stage}",
            description=desc,
            user_id=user_id,
            metadata_info={
                "from_stage": old_stage,
                "to_stage": request.to_stage,
                "reason": request.reason,
            },
        )

        return lead

    async def get_board(
        self,
        organisation_id: uuid.UUID,
        user_id: uuid.UUID,
        user_role: str,
        search: str | None = None,
        priority: str | None = None,
        assigned_to_id: uuid.UUID | None = None,
    ) -> PipelineBoardResponse:
        filters = [
            Lead.organisation_id == organisation_id,
            Lead.is_active == True,
        ]

        # Counsellor restriction
        if user_role == "counsellor":
            filters.append(Lead.assigned_to_id == user_id)
        elif assigned_to_id:
            filters.append(Lead.assigned_to_id == assigned_to_id)

        if priority:
            filters.append(Lead.priority == priority)

        if search:
            filters.append(
                Lead.first_name.ilike(f"%{search}%")
                | Lead.last_name.ilike(f"%{search}%")
                | Lead.phone.contains(search)
            )

        query = select(Lead).where(and_(*filters)).order_by(Lead.updated_at.desc())
        leads_res = await self.db.execute(query)
        leads = leads_res.scalars().all()

        # Group by stages
        grouped: dict[str, list[LeadResponse]] = {s: [] for s in PIPELINE_STAGES_ORDER}
        for l in leads:
            if l.status in grouped:
                grouped[l.status].append(LeadResponse.model_validate(l))
            else:
                grouped["New Enquiry"].append(LeadResponse.model_validate(l))

        columns = []
        for idx, stage in enumerate(PIPELINE_STAGES_ORDER, start=1):
            stage_leads = grouped[stage]
            columns.append(
                StageColumn(
                    stage=stage,
                    order=idx,
                    leads=stage_leads,
                    count=len(stage_leads),
                )
            )

        return PipelineBoardResponse(stages=columns, total_leads=len(leads))
