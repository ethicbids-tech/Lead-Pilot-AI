# LeadPilot AI — Phase 9 Subscription Enforcement Validation
**Date:** 2026-12-08  
**Status:** **PASS (Backend-Enforced)**

- **Lead Limits:** Enforced in `LeadService.check_plan_limits()` and CSV import (`backend/app/services/lead_service.py`).
- **Seat Limits:** Enforced in `OrganisationService._assert_seat_limit()` on both `invite_member` and `accept_invite` (`test_usage_dashboard_and_seat_limit_enforcement`).
- **AI Monthly Quota:** Enforced in `AIService.check_monthly_quota()` (`test_ai_usage_tracking_and_limit_enforcement`).
- **Plan Switching & Downgrades:** `PATCH /api/v1/organisations/{org_id}/plan` restricted to `owner`/`super_admin`; downgrades blocked with `409` if current active leads or seats exceed target limits.
- **Suspended/Inactive Access:** `Organisation.is_active` and `User.is_active` / `Membership.is_active` enforced server-side.
