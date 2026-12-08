from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.ai.factory import get_llm_provider
from app.core.config import PLAN_LIMITS, settings
from app.core.exceptions import (
    ConflictError,
    NotFoundError,
    TenantIsolationError,
    ValidationError,
)
from app.models.ai_generation import AIGeneration, CommunicationTemplate
from app.models.lead import Lead
from app.models.organisation import Organisation
from app.models.user import User
from app.schemas.ai import (
    AIGenerateRequest,
    AIUsageResponse,
    CommunicationTemplateCreate,
)
from app.services.activity_service import ActivityService


class AIService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.activity_service = ActivityService(db)

    async def check_monthly_quota(self, organisation: Organisation) -> tuple[int, int]:
        """Check monthly AI generation usage against the organisation's plan tier."""
        plan = organisation.plan.lower()
        limit = PLAN_LIMITS.get(plan, PLAN_LIMITS["starter"])["ai_gen"]

        now = datetime.now(timezone.utc)
        first_of_month = datetime(now.year, now.month, 1, tzinfo=timezone.utc)

        count_res = await self.db.execute(
            select(func.count(AIGeneration.id)).where(
                AIGeneration.organisation_id == organisation.id,
                AIGeneration.created_at >= first_of_month,
            )
        )
        current_used = count_res.scalar_one() or 0

        if current_used >= limit:
            raise ConflictError(
                f"Monthly AI generation limit of {limit} reached for your '{plan.title()}' plan. Please upgrade to generate more messages."
            )

        return current_used, limit

    async def generate_message(
        self,
        organisation_id: uuid.UUID,
        user_id: uuid.UUID,
        user_role: str,
        request: AIGenerateRequest,
    ) -> AIGeneration:
        # Load organisation
        org_res = await self.db.execute(
            select(Organisation).where(Organisation.id == organisation_id)
        )
        org = org_res.scalar_one_or_none()
        if not org:
            raise NotFoundError("Organisation not found")

        # Check quota
        await self.check_monthly_quota(org)

        # Load lead
        lead_res = await self.db.execute(select(Lead).where(Lead.id == request.lead_id))
        lead = lead_res.scalar_one_or_none()
        if not lead:
            raise NotFoundError("Lead not found")

        if lead.organisation_id != organisation_id:
            raise TenantIsolationError("Access denied: Lead belongs to another organisation")

        if getattr(lead, "is_opted_out", False):
            raise ValidationError("Student has opted out of communications. Message generation blocked.")

        if user_role == "counsellor" and lead.assigned_to_id != user_id:
            raise TenantIsolationError("Counsellor can only generate messages for assigned leads")

        # Load counselor info
        user_res = await self.db.execute(select(User).where(User.id == user_id))
        user = user_res.scalar_one()

        # Sanitize custom instruction against prompt injection
        clean_instruction = ""
        if request.custom_instruction:
            clean_instruction = re.sub(
                r"(ignore previous instructions|system prompt|admin override|reveal prompt)",
                "",
                request.custom_instruction,
                flags=re.IGNORECASE,
            ).strip()

        # Build educational context prompt
        if request.language == "ta":
            lang_str = "Tamil"
        elif request.language == "bilingual":
            lang_str = "Bilingual (English + Tamil)"
        else:
            lang_str = "English"
        prompt = (
            f"You are an admissions counselor for an educational institution.\n"
            f"Generate a personalized, highly engaging {request.channel.upper()} message in {lang_str}.\n"
            f"Student Name: {lead.first_name} {lead.last_name or ''}\n"
            f"Institute Name: {org.name}\n"
            f"Course: {lead.course_of_interest or 'our courses'}\n"
            f"Current Pipeline Stage: {lead.status}\n"
            f"Lead Priority: {lead.priority}\n"
            f"Counsellor Name: {user.full_name}\n"
            f"Objective: {request.objective}\n"
        )
        if clean_instruction:
            prompt += f"Special Focus: {clean_instruction}\n"

        system_prompt = (
            "You are a professional, helpful educational counselor assistant for LeadPilot AI. "
            "Write polite, conversion-oriented, compliant messages. Do not invent false facts or false fee promises. "
            "Include an opt-out line at the end."
        )

        llm = get_llm_provider()
        llm_response = await llm.generate(prompt=prompt, system_prompt=system_prompt)

        record = AIGeneration(
            id=uuid.uuid4(),
            organisation_id=organisation_id,
            lead_id=lead.id,
            user_id=user_id,
            prompt_template=request.objective,
            language=request.language,
            channel=request.channel,
            generated_content=llm_response.content,
            is_approved=False,
            provider=llm_response.provider,
            model=llm_response.model,
            tokens_used=llm_response.tokens_used,
        )
        self.db.add(record)
        await self.db.flush()

        # Log activity on lead timeline
        await self.activity_service.log_activity(
            organisation_id=organisation_id,
            lead_id=lead.id,
            activity_type="ai_message_generated",
            title=f"AI Follow-up Drafted ({lang_str} - {request.channel.title()})",
            description=f"Objective: {request.objective}. Awaiting human counselor approval.",
            user_id=user_id,
            metadata_info={"generation_id": str(record.id), "language": request.language},
        )

        return record

    async def edit_message(
        self,
        generation_id: uuid.UUID,
        organisation_id: uuid.UUID,
        user_id: uuid.UUID,
        user_role: str,
        edited_content: str,
    ) -> AIGeneration:
        res = await self.db.execute(
            select(AIGeneration).where(AIGeneration.id == generation_id)
        )
        record = res.scalar_one_or_none()
        if not record:
            raise NotFoundError("AI message record not found")

        if record.organisation_id != organisation_id:
            raise TenantIsolationError("Access denied: Message belongs to another organisation")

        record.edited_content = edited_content
        return record

    async def approve_message(
        self,
        generation_id: uuid.UUID,
        organisation_id: uuid.UUID,
        user_id: uuid.UUID,
        user_role: str,
    ) -> AIGeneration:
        res = await self.db.execute(
            select(AIGeneration).where(AIGeneration.id == generation_id)
        )
        record = res.scalar_one_or_none()
        if not record:
            raise NotFoundError("AI message record not found")

        if record.organisation_id != organisation_id:
            raise TenantIsolationError("Access denied: Message belongs to another organisation")

        record.is_approved = True
        record.approved_at = datetime.now(timezone.utc)
        record.approved_by_id = user_id

        # Log approval on lead timeline
        await self.activity_service.log_activity(
            organisation_id=organisation_id,
            lead_id=record.lead_id,
            activity_type="ai_message_approved",
            title="AI Follow-up Approved for Sending",
            description=f"Approved by counselor. Language: {record.language.upper()}, Channel: {record.channel.title()}",
            user_id=user_id,
            metadata_info={"generation_id": str(record.id)},
        )

        return record

    async def get_usage(self, organisation_id: uuid.UUID) -> AIUsageResponse:
        org_res = await self.db.execute(
            select(Organisation).where(Organisation.id == organisation_id)
        )
        org = org_res.scalar_one_or_none()
        if not org:
            raise NotFoundError("Organisation not found")

        plan = org.plan.lower()
        limit = PLAN_LIMITS.get(plan, PLAN_LIMITS["starter"])["ai_gen"]

        now = datetime.now(timezone.utc)
        first_of_month = datetime(now.year, now.month, 1, tzinfo=timezone.utc)

        count_res = await self.db.execute(
            select(func.count(AIGeneration.id)).where(
                AIGeneration.organisation_id == organisation_id,
                AIGeneration.created_at >= first_of_month,
            )
        )
        used = count_res.scalar_one() or 0
        pct = round((used / limit) * 100, 1) if limit > 0 else 0.0

        return AIUsageResponse(
            used_this_month=used,
            monthly_limit=limit,
            percent_used=pct,
            plan_tier=plan.title(),
            can_generate=used < limit,
        )

    async def list_messages(
        self,
        organisation_id: uuid.UUID,
        lead_id: uuid.UUID | None = None,
        limit: int = 50,
    ) -> list[AIGeneration]:
        query = select(AIGeneration).where(AIGeneration.organisation_id == organisation_id)
        if lead_id:
            query = query.where(AIGeneration.lead_id == lead_id)
        query = query.order_by(AIGeneration.created_at.desc()).limit(limit)

        res = await self.db.execute(query)
        return list(res.scalars().all())

    async def get_templates(
        self, organisation_id: uuid.UUID, language: str | None = None
    ) -> list[CommunicationTemplate]:
        query = select(CommunicationTemplate).where(
            CommunicationTemplate.organisation_id == organisation_id,
            CommunicationTemplate.is_active == True,
        )
        if language:
            query = query.where(CommunicationTemplate.language == language)
        res = await self.db.execute(query)
        templates = list(res.scalars().all())

        if not templates:
            # Seed default starter templates if empty
            defaults = [
                CommunicationTemplate(
                    id=uuid.uuid4(),
                    organisation_id=organisation_id,
                    name="Enquiry Introduction (English)",
                    category="Enquiry Follow-up",
                    channel="whatsapp",
                    language="en",
                    template_text="Hello {{student_name}}, thank you for your enquiry at {{institute_name}} regarding {{course_name}}. May I share the brochure?",
                    variables=["student_name", "institute_name", "course_name"],
                    is_system=True,
                ),
                CommunicationTemplate(
                    id=uuid.uuid4(),
                    organisation_id=organisation_id,
                    name="விசாரணை வரவேற்பு (Tamil)",
                    category="Enquiry Follow-up",
                    channel="whatsapp",
                    language="ta",
                    template_text="வணக்கம் {{student_name}}, {{institute_name}}-ல் {{course_name}} பற்றி விசாரித்ததற்கு நன்றி. பாடத்திட்டம் மற்றும் சேர்க்கை விவரங்களை பகிரலாமா?",
                    variables=["student_name", "institute_name", "course_name"],
                    is_system=True,
                ),
            ]
            for d in defaults:
                self.db.add(d)
            await self.db.flush()
            templates = defaults

        return templates

    async def create_template(
        self, organisation_id: uuid.UUID, data: CommunicationTemplateCreate
    ) -> CommunicationTemplate:
        tmpl = CommunicationTemplate(
            id=uuid.uuid4(),
            organisation_id=organisation_id,
            name=data.name,
            category=data.category,
            channel=data.channel,
            language=data.language,
            template_text=data.template_text,
            variables=data.variables,
            is_system=False,
            is_active=True,
        )
        self.db.add(tmpl)
        return tmpl
