from __future__ import annotations

import csv
import io
import re
import uuid
from typing import Any

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import PLAN_LIMITS
from app.core.exceptions import (
    ConflictError,
    NotFoundError,
    TenantIsolationError,
    ValidationError,
)
from app.models.activity import Activity
from app.models.lead import Lead
from app.models.membership import Membership
from app.models.organisation import Organisation
from app.schemas.lead import (
    CSVImportResult,
    CSVImportRowResult,
    LeadCreate,
    LeadDuplicateCheckResponse,
    LeadUpdate,
    normalize_phone,
)
from app.services.activity_service import ActivityService


def sanitize_csv_value(val: str | None) -> str | None:
    """Neutralize potential CSV formula injection vectors (=, +, -, @, \t, \r)."""
    if not val:
        return val
    cleaned = val.strip()
    if cleaned and cleaned[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + cleaned
    return cleaned


class LeadService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.activity_service = ActivityService(db)

    async def check_plan_limits(self, organisation_id: uuid.UUID) -> None:
        """Check if organisation has reached its plan's maximum lead capacity."""
        org_res = await self.db.execute(
            select(Organisation).where(Organisation.id == organisation_id)
        )
        org = org_res.scalar_one_or_none()
        if not org:
            raise NotFoundError("Organisation not found")

        plan = org.plan.lower()
        limit = PLAN_LIMITS.get(plan, PLAN_LIMITS["starter"])["leads"]

        count_res = await self.db.execute(
            select(func.count(Lead.id)).where(
                Lead.organisation_id == organisation_id,
                Lead.is_active == True,
            )
        )
        current_count = count_res.scalar_one() or 0

        if current_count >= limit:
            raise ConflictError(
                f"Lead limit of {limit} reached for your '{plan.title()}' plan. Please upgrade to add more leads."
            )

    async def detect_duplicates(
        self,
        organisation_id: uuid.UUID,
        phone: str,
        email: str | None = None,
        exclude_lead_id: uuid.UUID | None = None,
    ) -> LeadDuplicateCheckResponse:
        """Check for existing leads with same normalized phone or email within the organisation."""
        clean_target_phone = normalize_phone(phone)
        
        # Build query for matching leads in same org
        query = select(Lead).where(
            Lead.organisation_id == organisation_id,
            Lead.is_active == True,
        )
        if exclude_lead_id:
            query = query.where(Lead.id != exclude_lead_id)

        leads_res = await self.db.execute(query)
        leads = leads_res.scalars().all()

        matched_lead: Lead | None = None
        duplicate_by: list[str] = []

        for lead in leads:
            is_phone_match = normalize_phone(lead.phone) == clean_target_phone
            is_email_match = bool(email and lead.email and lead.email.lower() == email.lower())

            if is_phone_match or is_email_match:
                matched_lead = lead
                if is_phone_match:
                    duplicate_by.append("phone")
                if is_email_match:
                    duplicate_by.append("email")
                break

        if matched_lead:
            return LeadDuplicateCheckResponse(
                has_duplicate=True,
                duplicate_by=duplicate_by,
                matched_lead_id=matched_lead.id,
                matched_lead_name=f"{matched_lead.first_name} {matched_lead.last_name or ''}".strip(),
                matched_lead_status=matched_lead.status,
            )

        return LeadDuplicateCheckResponse(has_duplicate=False, duplicate_by=[])

    async def create_lead(
        self,
        organisation_id: uuid.UUID,
        creator_user_id: uuid.UUID,
        data: LeadCreate,
        allow_duplicate: bool = False,
    ) -> Lead:
        await self.check_plan_limits(organisation_id)

        # Check duplicate
        dup_check = await self.detect_duplicates(
            organisation_id=organisation_id,
            phone=data.phone,
            email=data.email,
        )
        if dup_check.has_duplicate and not allow_duplicate:
            dup_field = " and ".join(dup_check.duplicate_by)
            raise ConflictError(
                f"A lead with matching {dup_field} already exists: {dup_check.matched_lead_name} ({dup_check.matched_lead_status})"
            )

        # Verify assigned counsellor if specified
        if data.assigned_to_id:
            await self._verify_membership(organisation_id, data.assigned_to_id)

        lead = Lead(
            id=uuid.uuid4(),
            organisation_id=organisation_id,
            created_by_id=creator_user_id,
            first_name=data.first_name,
            last_name=data.last_name,
            email=data.email,
            phone=data.phone,
            alternate_phone=data.alternate_phone,
            course_of_interest=data.course_of_interest,
            source=data.source,
            status=data.status,
            priority=data.priority,
            score=data.score,
            assigned_to_id=data.assigned_to_id,
            notes=data.notes,
            custom_fields=data.custom_fields,
            is_active=True,
        )
        self.db.add(lead)
        await self.db.flush()

        # Log creation activity
        await self.activity_service.log_activity(
            organisation_id=organisation_id,
            lead_id=lead.id,
            activity_type="lead_created",
            title=f"Lead enquiry created ({lead.source})",
            description=f"Initial course of interest: {lead.course_of_interest or 'General'}",
            user_id=creator_user_id,
        )

        return lead

    async def get_lead(
        self,
        lead_id: uuid.UUID,
        organisation_id: uuid.UUID,
        user_id: uuid.UUID,
        user_role: str,
    ) -> Lead:
        res = await self.db.execute(select(Lead).where(Lead.id == lead_id))
        lead = res.scalar_one_or_none()
        if not lead:
            raise NotFoundError("Lead not found")

        # Tenant isolation
        if lead.organisation_id != organisation_id:
            raise TenantIsolationError("Access forbidden: lead belongs to another organisation")

        # Counsellor view restriction
        if user_role == "counsellor" and lead.assigned_to_id != user_id:
            raise TenantIsolationError("Counsellor cannot view unassigned leads")

        return lead

    async def list_leads(
        self,
        organisation_id: uuid.UUID,
        user_id: uuid.UUID,
        user_role: str,
        search: str | None = None,
        status: str | None = None,
        priority: str | None = None,
        assigned_to_id: uuid.UUID | None = None,
        course: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Lead], int]:
        filters = [
            Lead.organisation_id == organisation_id,
            Lead.is_active == True,
        ]

        # Role-based restriction
        if user_role == "counsellor":
            filters.append(Lead.assigned_to_id == user_id)
        elif assigned_to_id:
            filters.append(Lead.assigned_to_id == assigned_to_id)

        if status:
            filters.append(Lead.status == status)

        if priority:
            filters.append(Lead.priority == priority)

        if course:
            filters.append(Lead.course_of_interest.ilike(f"%{course}%"))

        if search:
            search_clean = search.strip()
            digits = re.sub(r"\D", "", search_clean)
            search_conditions = [
                Lead.first_name.ilike(f"%{search_clean}%"),
                Lead.last_name.ilike(f"%{search_clean}%"),
                Lead.email.ilike(f"%{search_clean}%"),
            ]
            if len(digits) >= 3:
                search_conditions.append(Lead.phone.contains(digits))
            filters.append(or_(*search_conditions))

        # Total count
        count_q = select(func.count(Lead.id)).where(and_(*filters))
        total_res = await self.db.execute(count_q)
        total = total_res.scalar_one() or 0

        # Paginated items
        offset = (page - 1) * page_size
        items_q = (
            select(Lead)
            .where(and_(*filters))
            .order_by(Lead.created_at.desc())
            .offset(offset)
            .limit(page_size)
        )
        items_res = await self.db.execute(items_q)
        items = list(items_res.scalars().all())

        return items, total

    async def update_lead(
        self,
        lead_id: uuid.UUID,
        organisation_id: uuid.UUID,
        user_id: uuid.UUID,
        user_role: str,
        data: LeadUpdate,
    ) -> Lead:
        lead = await self.get_lead(lead_id, organisation_id, user_id, user_role)

        # Check phone/email duplicate if changed
        if data.phone or data.email:
            new_phone = data.phone or lead.phone
            new_email = data.email if data.email is not None else lead.email
            dup_check = await self.detect_duplicates(
                organisation_id=organisation_id,
                phone=new_phone,
                email=new_email,
                exclude_lead_id=lead.id,
            )
            if dup_check.has_duplicate:
                raise ConflictError(
                    f"Update conflict: Another lead exists with same {','.join(dup_check.duplicate_by)}: {dup_check.matched_lead_name}"
                )

        update_dict = data.model_dump(exclude_unset=True)
        changes = []

        for field, new_val in update_dict.items():
            old_val = getattr(lead, field)
            if old_val != new_val:
                changes.append(f"{field}: '{old_val}' → '{new_val}'")
                setattr(lead, field, new_val)

        if changes:
            await self.activity_service.log_activity(
                organisation_id=organisation_id,
                lead_id=lead.id,
                activity_type="lead_updated",
                title="Lead details updated",
                description="; ".join(changes[:4]),
                user_id=user_id,
                metadata_info={"changed_fields": list(update_dict.keys())},
            )

        return lead

    async def assign_lead(
        self,
        lead_id: uuid.UUID,
        organisation_id: uuid.UUID,
        actor_user_id: uuid.UUID,
        actor_role: str,
        target_user_id: uuid.UUID | None,
    ) -> Lead:
        lead = await self.get_lead(lead_id, organisation_id, actor_user_id, actor_role)

        if target_user_id:
            target_member = await self._verify_membership(organisation_id, target_user_id)
            target_name = target_member.user_id
        else:
            target_name = "Unassigned"

        old_assigned = lead.assigned_to_id
        lead.assigned_to_id = target_user_id

        await self.activity_service.log_activity(
            organisation_id=organisation_id,
            lead_id=lead.id,
            activity_type="counsellor_assigned",
            title=f"Lead assigned to counsellor",
            description=f"Previous: {old_assigned or 'Unassigned'} → New: {target_user_id or 'Unassigned'}",
            user_id=actor_user_id,
        )

        return lead

    async def delete_lead(
        self,
        lead_id: uuid.UUID,
        organisation_id: uuid.UUID,
        user_id: uuid.UUID,
        user_role: str,
    ) -> None:
        if user_role not in ("super_admin", "owner", "admission_manager"):
            raise TenantIsolationError("Counsellors and Viewers cannot delete leads")

        lead = await self.get_lead(lead_id, organisation_id, user_id, user_role)
        lead.is_active = False

        await self.activity_service.log_activity(
            organisation_id=organisation_id,
            lead_id=lead.id,
            activity_type="lead_deleted",
            title="Lead marked inactive / deleted",
            user_id=user_id,
        )

    async def import_csv(
        self,
        organisation_id: uuid.UUID,
        user_id: uuid.UUID,
        csv_content: str,
        skip_duplicates: bool = True,
        default_course: str | None = None,
        default_source: str = "CSV Import",
    ) -> CSVImportResult:
        """Parse, validate, and import multiple leads from CSV text."""
        reader = csv.DictReader(io.StringIO(csv_content))
        if not reader.fieldnames:
            raise ValidationError("CSV file is empty or missing headers")

        # Map header variations to standardized fields
        header_map = {}
        for h in reader.fieldnames:
            h_norm = h.strip().lower().replace(" ", "_")
            if h_norm in ("first_name", "firstname", "name", "student_name", "candidate_name"):
                header_map["first_name"] = h
            elif h_norm in ("last_name", "lastname", "surname"):
                header_map["last_name"] = h
            elif h_norm in ("phone", "mobile", "contact_number", "phone_number"):
                header_map["phone"] = h
            elif h_norm in ("email", "email_id", "email_address"):
                header_map["email"] = h
            elif h_norm in ("course", "course_of_interest", "program"):
                header_map["course_of_interest"] = h
            elif h_norm in ("source", "lead_source"):
                header_map["source"] = h

        if "phone" not in header_map:
            raise ValidationError("CSV must contain a 'phone' or 'mobile' column")
        if "first_name" not in header_map:
            raise ValidationError("CSV must contain a 'name' or 'first_name' column")

        imported = 0
        skipped = 0
        failed = 0
        row_results: list[CSVImportRowResult] = []

        # Get current plan limit
        org_res = await self.db.execute(select(Organisation).where(Organisation.id == organisation_id))
        org = org_res.scalar_one()
        limit = PLAN_LIMITS.get(org.plan.lower(), PLAN_LIMITS["starter"])["leads"]

        count_res = await self.db.execute(
            select(func.count(Lead.id)).where(
                Lead.organisation_id == organisation_id,
                Lead.is_active == True,
            )
        )
        current_count = count_res.scalar_one() or 0

        for idx, row in enumerate(reader, start=2):
            raw_phone = row.get(header_map["phone"], "").strip()
            raw_name = sanitize_csv_value(row.get(header_map["first_name"], "").strip())
            raw_last_name = sanitize_csv_value(row.get(header_map.get("last_name", ""), "").strip() or None)
            raw_email = row.get(header_map.get("email", ""), "").strip() or None
            raw_course = sanitize_csv_value(row.get(header_map.get("course_of_interest", ""), "").strip() or default_course)
            raw_source = sanitize_csv_value(row.get(header_map.get("source", ""), "").strip() or default_source)

            if not raw_phone or len(normalize_phone(raw_phone)) < 7:
                failed += 1
                row_results.append(
                    CSVImportRowResult(
                        row_number=idx,
                        status="failed",
                        phone=raw_phone,
                        error="Invalid or missing phone number",
                    )
                )
                continue

            if not raw_name:
                failed += 1
                row_results.append(
                    CSVImportRowResult(
                        row_number=idx,
                        status="failed",
                        phone=raw_phone,
                        error="Missing first name",
                    )
                )
                continue

            # Duplicate check
            dup_check = await self.detect_duplicates(organisation_id, raw_phone, raw_email)
            if dup_check.has_duplicate:
                if skip_duplicates:
                    skipped += 1
                    row_results.append(
                        CSVImportRowResult(
                            row_number=idx,
                            status="skipped_duplicate",
                            phone=raw_phone,
                            lead_name=raw_name,
                            error=f"Duplicate with {dup_check.matched_lead_name}",
                        )
                    )
                    continue

            # Capacity check
            if current_count + imported >= limit:
                failed += 1
                row_results.append(
                    CSVImportRowResult(
                        row_number=idx,
                        status="failed",
                        phone=raw_phone,
                        lead_name=raw_name,
                        error=f"Plan capacity of {limit} leads reached",
                    )
                )
                continue

            # Create lead
            lead = Lead(
                id=uuid.uuid4(),
                organisation_id=organisation_id,
                created_by_id=user_id,
                first_name=raw_name,
                last_name=raw_last_name,
                email=raw_email,
                phone=raw_phone,
                course_of_interest=raw_course,
                source=raw_source,
                status="New Enquiry",
                priority="Warm",
                score=50,
                is_active=True,
            )
            self.db.add(lead)
            await self.db.flush()

            await self.activity_service.log_activity(
                organisation_id=organisation_id,
                lead_id=lead.id,
                activity_type="csv_imported",
                title="Lead created via CSV import",
                user_id=user_id,
            )

            imported += 1
            row_results.append(
                CSVImportRowResult(
                    row_number=idx,
                    status="imported",
                    lead_id=lead.id,
                    lead_name=f"{raw_name} {raw_last_name or ''}".strip(),
                    phone=raw_phone,
                )
            )

        return CSVImportResult(
            total_rows=len(row_results),
            imported_count=imported,
            skipped_duplicates_count=skipped,
            failed_count=failed,
            results=row_results,
        )

    async def _verify_membership(self, organisation_id: uuid.UUID, user_id: uuid.UUID) -> Membership:
        """Ensure the user is an active member of this organisation."""
        res = await self.db.execute(
            select(Membership).where(
                Membership.organisation_id == organisation_id,
                Membership.user_id == user_id,
                Membership.is_active == True,
            )
        )
        membership = res.scalar_one_or_none()
        if not membership:
            raise ValidationError("Target counsellor does not belong to this organisation")
        return membership
