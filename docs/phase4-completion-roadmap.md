# LeadPilot AI — Phase 4 Completion Roadmap
**Company:** Ethicbids Technologies  
**Date:** 2026-12-08  
**Current Baseline:** Phase 4 Milestone 0 & Milestone 1 complete (92/92 backend tests, 4/4 frontend tests, 16/16 Next.js routes).

---

## 1. Completed Milestones

| Milestone | Scope | Verification Status |
|---|---|---|
| **M0 — Stabilisation** | Python 3.14.4 + SQLAlchemy `2.1.9` pinned; lockfile & env verified | ✅ Verified (`docs/phase4-stabilisation-report.md`) |
| **M1 — Email Invitation System** | Hashed tokens (`SHA-256`), expiry, revocation, resend + rotation, RBAC, tenant isolation, `AuditService` logging, email provider abstraction, Team UI + `/invite/accept` page | ✅ Verified (`docs/phase4-milestone1-report.md`, 16 invitation tests) |

---

## 2. Audit Findings & Remaining Gaps

### Milestone 2 — Invitation Lifecycle and Email Reliability
- **Implemented:** Hashed token creation, preview, acceptance, expiry, revocation, resend/rotation, `ConsoleEmailProvider` & `SmtpEmailProvider`, audit logging.
- **Gaps identified:**
  1. **Existing member invitation:** `invite_member` does not check if an active member with that email already exists in the organisation before issuing an invite.
  2. **Email delivery retry & status tracking:** `SmtpEmailProvider` fails on first transient exception without bounded retry, and `OrganisationInvite` does not persist delivery status (`email_sent` / `delivery_error`) for visibility in the Team UI.
  3. **Audit & email failure tests:** No dedicated unit/integration test simulating SMTP failure to verify honest `email_sent=False` reporting and retry behaviour.

### Milestone 3 — Account and Team Management
- **Implemented:** `GET/PATCH /users/me`, `GET /organisations/{id}/members`.
- **Gaps identified:**
  1. **Member management endpoints missing:** No backend endpoints or UI to change a member's role, activate/deactivate a member, or remove a member from an organisation.
  2. **Last-owner protection missing:** Nothing prevents removing or demoting the last active `owner` of an organisation.
  3. **User profile & password change UI missing:** Settings page displays user name/email as read-only disabled inputs; no profile update or password change flow.
  4. **RBAC test coverage for auditor/viewer:** Need explicit tests ensuring `auditor` has read-only access and cannot mutate leads/invites/members.

### Milestone 4 — Notifications and Follow-up Reliability
- **Implemented:** Follow-up tasks, overdue sweep (`POST /followups/run-overdue-check`), header bell icon placeholder (static button with commented-out dot).
- **Gaps identified:**
  1. **No notifications table/API:** No persistent `notifications` model, Alembic migration, or `/api/v1/notifications` endpoints.
  2. **No in-app notification centre:** Header bell button is non-functional.
  3. **No event-driven/scheduled notification generation:** Overdue follow-ups, escalations, and invitations do not create deduplicated in-app notifications.

### Milestone 5 — SaaS Subscription and Usage Management
- **Implemented:** `PLAN_LIMITS` in `config.py` (`starter`, `growth`, `business`), lead limit checks in `lead_service.py`, AI monthly quota checks in `ai_service.py`.
- **Gaps identified:**
  1. **Team seat limit not enforced:** `PLAN_LIMITS["users"]` is defined (`3`, `10`, `50`) but never checked when inviting or accepting members.
  2. **No usage summary API:** No endpoint returning current active leads, active team seats, and monthly AI usage vs plan limits.
  3. **No plan management endpoint:** No endpoint or UI to view live usage meters or switch plans (within commercial configuration rules without fake payment simulation).

### Milestone 6 — Institutional Settings and Compliance
- **Implemented:** `PATCH /organisations/{id}` backend endpoint exists, lead opt-out flag (`is_opted_out`) enforced in recovery & AI services, communication templates CRUD in `ai.py`.
- **Gaps identified:**
  1. **Settings page save button is disconnected:** `settings/page.tsx` `handleSaveOrg` only sets local `savedSuccess` state without calling `PATCH /api/v1/organisations/{id}`.
  2. **Institution settings schema/UI incomplete:** No UI/persistence for institution branding, courses/programmes list, default AI language preference (`en`/`ta`/`bilingual`), or data export (CSV/JSON).
  3. **Account deactivation / data export:** No `/users/me/export` or `/organisations/{id}/export` and account deactivation workflow.

### Milestone 7 — Product Experience and UX Completion
- **Implemented:** 16 Next.js routes including Dashboard, Leads, Pipeline, Follow-ups, Recovery, AI Assistant, Reports, Team, Settings, Login, Register, Invite Accept.
- **Gaps identified:**
  1. **No `/leads/[id]` detail page:** Clicking a lead in Leads/Dashboard/Pipeline has no dedicated detail route for full timeline, score explainability, opt-out toggle, and activity logging.
  2. **Header search & notifications:** Header search button is unlinked; bell dropdown needs real notifications.
  3. **Responsive & toast feedback:** Some actions use inline banners only; mobile drawer/navigation on small screens needs verification.

### Cross-Cutting Security, DB & Production Readiness
- **Known security gaps to check & harden:**
  1. **Swagger/ReDoc in production:** `backend/app/main.py` currently exposes `docs_url="/docs"` and `redoc_url="/redoc"` unconditionally, even when `ENVIRONMENT=production`.
  2. **CSV formula injection:** `lead_service.py` CSV export/import handling should sanitize leading `=`, `+`, `-`, `@` characters where exported or stored.
  3. **CORS & secret validation:** Ensure production startup warns/validates default `SECRET_KEY` and wildcard CORS.

---

## 3. Remaining Milestones & Acceptance Criteria

| Milestone | Key Deliverables | Acceptance Criteria |
|---|---|---|
| **M2 — Invite Lifecycle & Email Reliability** | Existing-member check, SMTP retry (with bounded backoff), delivery status persistence, SMTP failure & retry tests | Existing members cannot be re-invited (`409`); transient SMTP errors retry cleanly; failed delivery records `email_sent=False` honestly; all invite tests pass |
| **M3 — Account & Team Management** | Member role update, activation/deactivation, removal, last-owner guard, user profile update & password change, Team & Settings UI wired | Last owner cannot be demoted/removed (`409`); RBAC enforced for owner/manager/counsellor/auditor/viewer; profile & password update works E2E |
| **M4 — Notifications & Follow-up Reliability** | `notifications` table + migration, deduplicated notification creation on overdue/escalation/invite, `/notifications` API, Header bell dropdown + preferences | Overdue sweep creates deduplicated notifications; mark read / mark all read works; header badge reflects unread count |
| **M5 — SaaS Subscription & Usage** | Team seat limit enforcement (`PLAN_LIMITS["users"]`), `GET /organisations/{id}/usage`, plan tier switch (config-driven, no fake payment), Settings usage dashboard | Inviting/accepting beyond seat limit returns `409`; usage endpoint returns exact DB counts; Settings shows live progress bars |
| **M6 — Institutional Settings & Compliance** | Wire `PATCH /organisations/{id}` in Settings, courses/branding/language preferences, org data export (JSON/CSV), account deactivation, opt-out compliance check | Settings persists to DB; org export returns tenant-scoped data with CSV formula sanitization; deactivated accounts cannot log in |
| **M7 — UX Completion** | `/leads/[id]` detail page, mobile sidebar drawer, header quick search, clean error/empty/loading states across all pages | All routes compile cleanly; `/leads/[id]` shows full timeline, score explanation, opt-out toggle |
| **Security, DB & E2E** | Disable `/docs`/`/redoc` in production, CSV formula sanitization, migration 001→head fresh DB verification, Workflows A–D automated tests, security & deployment docs | All security tests pass; Workflows A–D pass; `docs/phase4-security-audit.md`, `docs/production-readiness-checklist.md`, `docs/phase4-release-report.md` complete |
