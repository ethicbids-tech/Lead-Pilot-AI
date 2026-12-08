# LeadPilot AI — Phase 5 Security & Privacy Release Audit
**Date:** 2026-12-08  
**Classification:** Internal Release Security Review

---

## 1. Adversarial Security Review

| Control | Implementation | Verification |
|---|---|---|
| **Authentication & Passwords** | `bcrypt` password hashing (72-byte bounded), HS256 JWT access (30m) & refresh (7d) tokens with `type` claim validation | Verified (`test_auth.py`, `test_security_and_roles.py`) |
| **Immediate Access Revocation** | `get_current_user()` checks `User.is_active` and active `Membership.is_active` on every request and syncs `role` from DB; `/auth/refresh` checks `User.is_active` | Verified (`test_member_deactivation_and_user_deactivation_revoke_jwt_immediately`) |
| **RBAC & Privilege Escalation** | Server-side role checks (`owner`, `super_admin`, `admission_manager`, `counsellor`, `auditor`, `viewer`); `admission_manager` blocked from modifying/promoting `owner`; `super_admin` blocked from org invite/member APIs; last-owner guard enforced | Verified (`test_team_and_account.py`, `test_security_and_roles.py`) |
| **Subscription Control Integrity** | Lead, seat, and monthly AI limits are queried from actual DB counts (`Lead`, `Membership`, `AIGeneration`) against server-side `PLAN_LIMITS`; client cannot self-assign higher limits; downgrades blocked when active usage exceeds target limits | Verified (`test_subscription_and_settings.py`, `test_ai_generator.py`) |
| **Cross-Tenant IDOR** | All tenant resources scoped by JWT `organisation_id` or verified active `Membership` | Verified (`test_security_and_roles.py`, `test_invitations.py`) |
| **Invitation Token Security** | `secrets.token_urlsafe(32)` stored only as `SHA-256` digest; expiry, single-use, revocation, and resend token rotation enforced | Verified (`test_invitations.py`) |
| **Injection & Upload Hardening** | Parameterized SQLAlchemy ORM queries; AI custom instruction prompt-injection sanitization; CSV export formula-injection neutralization (`'=` prefix) | Verified (`test_security_and_roles.py`, `test_subscription_and_settings.py`) |
| **Rate Limiting & Prod Debug** | Sliding-window rate limiter on `/auth/*`, `*/invites*`, `*/invite`; `/docs`, `/redoc`, `/openapi.json` disabled when `ENVIRONMENT=production`; startup warning for default `SECRET_KEY` / wildcard CORS | Verified (`app/core/rate_limit.py`, `app/main.py`) |
| **Log & Error Hygiene** | Generic `500 Internal server error` handler; `ConsoleEmailProvider` redacts invite URLs in production; raw invite tokens never logged in audit records | Verified (`app/main.py`, `app/core/email.py`, `app/services/organisation_service.py`) |

---

## 2. Privacy Controls for Educational Institutions

- **Access Scoping:** Counsellors see only their assigned leads; `auditor` and `viewer` roles are read-only; owners/managers control team access and exports.
- **Consent & Opt-Out:** `is_opted_out=True` sets `recovery_score=0`, blocks AI message generation (`/ai/generate` and `/recovery/leads/{id}/generate-message`), and suppresses outreach recommendations.
- **Human-in-the-Loop:** All AI-generated drafts require manual human review/approval; no autonomous WhatsApp/SMS/email dispatch to students exists.
- **Data Export & Retention:** Tenant-scoped CSV/JSON export (`GET /organisations/{id}/export`) restricted to `owner`, `admission_manager`, and `auditor`; retention period configurable per institution (`settings.retention_days`).
- **Auditability:** `AuditLog` records sensitive mutations (`invite_*`, `member_*`, `organisation_updated`, `plan_changed`) with actor ID, timestamps, and state deltas.
- **Disclaimer:** Technical privacy controls are implemented; formal institutional legal compliance (e.g., DPDP Act 2023 sign-off / DPA) requires legal review by the deploying institution.
