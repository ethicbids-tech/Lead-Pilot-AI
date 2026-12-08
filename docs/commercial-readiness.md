# LeadPilot AI — SaaS Commercial Readiness
**Company:** Ethicbids Technologies  
**Date:** 2026-12-08

---

## 1. Subscription Plans & Enforced Quotas

Configured in `backend/app/core/config.py` (`PLAN_LIMITS`, `PLAN_PRICING_INR`):

| Feature / Quota | Starter (`₹999/mo` proposed) | Growth (`₹1,999/mo` proposed) | Business (`₹3,999/mo` proposed) |
|---|---|---|---|
| **Active Leads Limit** | 500 | 2,000 | 10,000 |
| **Active Team Seats** | 3 | 10 | 50 |
| **Monthly AI Generations** | 100 | 500 | 2,000 |
| **Bilingual EN / Tamil AI** | ✅ | ✅ | ✅ |
| **Recovery Intelligence** | ✅ | ✅ | ✅ |

All limits are enforced server-side from live DB counts (`Lead`, `Membership`, `AIGeneration`):
- Exceeding lead limit → `409 Conflict`
- Exceeding seat limit on invite or accept → `409 Conflict`
- Exceeding monthly AI quota → `409 Conflict`
- Downgrade blocked if current active leads or seats exceed target tier limits → `409 Conflict`
- Suspended/inactive organisations (`Organisation.is_active == False`) and deactivated users (`User.is_active == False`) are blocked from access.

---

## 2. Billing & Payment Gateway Specification (Not Yet Activated)

- **Current Pilot Model:** Manual/offline commercial invoicing by Ethicbids Technologies. Plan tiers are configured by owners via `PATCH /api/v1/organisations/{org_id}/plan` (no fake payment simulation).
- **Future Payment Integration Spec:** Razorpay / Stripe webhook handler verifying HMAC signature → updating `Organisation.plan` and recording `AuditLog` (`plan_changed`), with grace-period state before read-only suspension.

---

## 3. Pilot Onboarding & Support Workflow

1. Provision institution account and run `docs/pilot-onboarding-checklist.md`.
2. Owner invites Admission Manager, Counsellors, and Auditor via `/team`.
3. Import historical enquiries via CSV (`/leads`).
4. Support channel: `dev@ethicbids.com` / `success@ethicbids.com` with `X-Request-ID` correlation for diagnostics.
