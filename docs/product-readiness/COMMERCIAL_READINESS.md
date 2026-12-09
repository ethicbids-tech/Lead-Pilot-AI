# LeadPilot AI — Commercial & Privacy Readiness

**Date:** 2026-12-09

## 1. Commercial Feature Matrix
- **Implemented & Verified:** Multi-tenant onboarding, JWT auth + password change, 5-role RBAC, team invitations (`Idempotency-Key`), Lead CRUD + 5 MB CSV import + formula-sanitized export, 11-stage pipeline, follow-ups + overdue sweep, Recovery Intelligence, Mock/Anthropic AI with mandatory human approval & opt-out enforcement, analytics/reports, notifications, audit logs, usage quotas, account deactivation.
- **Partially Implemented:** Plan tier switching (DB tier only, offline billing), error monitoring (structured logging + `X-Request-ID`, no Sentry/APM), data deletion (soft lead delete & member removal, no automated GDPR org purge).
- **Not Implemented:** Online payment gateway (Stripe/Razorpay), automated trial lifecycle, self-serve password reset email flow, invoicing, in-app support widget, Redis multi-worker rate limiting.

## 2. Privacy & Legal Readiness (**REVIEW REQUIRED**)
Before onboarding real institutions/student PII under India's **DPDP Act** framework:
- Publish Privacy Policy, Terms of Service, and Subprocessor/Vendor disclosure (Render, Supabase, Vercel, Resend, Anthropic).
- Formalize student consent/opt-out retention, data breach response SLA, and AI-assisted communication disclosure.
- Complete qualified legal review (not certified by automated testing).
