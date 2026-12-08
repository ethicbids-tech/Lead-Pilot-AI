# LeadPilot AI — Phase 4 Security Audit
**Date:** 2026-12-08  
**Scope:** Full-stack adversarial review (Auth, RBAC, Multi-tenancy, Invitations, Exports, AI, Production Config)

---

## 1. Controls Verified

| Area | Control | Status |
|---|---|---|
| **Authentication & JWT** | HS256 JWT with `type` (`access`/`refresh`), expiry validation, bcrypt password hashing (`72`-byte bounded) | ✅ Verified (`test_auth.py`, `test_security_and_roles.py`) |
| **RBAC Enforcement** | Server-side `INVITER_ROLES` (`owner`, `super_admin`, `admission_manager`), `viewer`/`auditor` read-only enforcement, `counsellor` assigned-lead scoping | ✅ Verified (`test_team_and_account.py`, `test_security_and_roles.py`) |
| **Ownership Protection** | Last-owner guard blocks demotion, deactivation, or removal of the sole active `owner`, and blocks sole-owner account deactivation | ✅ Verified (`test_team_and_account.py`, `test_subscription_and_settings.py`) |
| **Privilege Escalation Prevention** | `admission_manager` cannot modify `owner` or promote any member to `owner`; `super_admin` blocked from org member/invite endpoints | ✅ Verified (`test_team_and_account.py`, `test_invitations.py`) |
| **Cross-Tenant IDOR** | All lead, recovery, pipeline, notification, member, invite, usage, and export queries scope by `organisation_id` from JWT or membership check | ✅ Verified (`test_security_and_roles.py`, `test_invitations.py`) |
| **Invitation Token Security** | `secrets.token_urlsafe(32)` hashed with `SHA-256` before storage; raw token never persisted; single-use, expiry, revocation, and resend rotation enforced | ✅ Verified (`test_invitations.py`) |
| **Rate Limiting** | `auth_rate_limit_middleware` sliding window (10 req / 60s per IP) applied to `/api/v1/auth/*`, `*/invites*`, and `*/invite` | ✅ Verified (`app/core/rate_limit.py`) |
| **SQL Injection** | Parameterized SQLAlchemy ORM queries only; verified with injection payloads | ✅ Verified (`test_security_and_roles.py`) |
| **CSV Formula Injection** | `GET /{org_id}/export?format=csv` neutralizes cells starting with `=`, `+`, `-`, `@`, `\t`, `\r` using a leading `'` | ✅ Verified (`test_subscription_and_settings.py`) |
| **AI Prompt Injection & Opt-Out** | Prompt sanitization + absolute opt-out block on both `/ai/generate` and `/recovery/leads/{id}/generate-message` + `recovery_score=0` | ✅ Verified (`test_ai_generator.py`, `test_recovery_scoring.py`) |
| **Production Debug & Secrets** | `/docs`, `/redoc`, `/openapi.json` disabled when `ENVIRONMENT=production`; startup warnings logged if default `SECRET_KEY` or wildcard CORS detected | ✅ Implemented (`app/main.py`) |
| **Sensitive Info in Logs** | `ConsoleEmailProvider` redacts `accept_url` when `ENVIRONMENT=production`; `SmtpEmailProvider` logs exception class names rather than credentials | ✅ Implemented (`app/core/email.py`) |

---

## 2. Vulnerabilities Identified & Remediated in Phase 4

1. **Plaintext invitation token storage (High):** Replaced with `SHA-256` token hashing (`organisation_service.py`), added `is_revoked`, and ensured `InviteResponse` never exposes tokens.
2. **Missing last-owner guard (Medium):** Added `_count_active_owners` checks on member role updates, deactivation, removal, and user account deactivation.
3. **Production OpenAPI/Swagger exposure (Low/Medium):** Disabled `/docs`, `/redoc`, and `/openapi.json` when `ENVIRONMENT=production`.
4. **CSV formula injection on export (Medium):** Added `_sanitize_csv_cell` in `GET /organisations/{org_id}/export?format=csv`.
5. **Unenforced team seat quota (Low):** Enforced `PLAN_LIMITS[plan]["users"]` on invitation creation and acceptance.
