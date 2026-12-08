# LeadPilot AI — Phase 4 Milestone 1 Report
**Milestone:** M0 Stabilisation + M1 Email Invitation System  
**Date:** 2026-12-08  
**Company:** EthicBids Technologies

---

## 1. Architecture Inspected

Before implementing Milestone 1, the existing codebase was audited across:
- **Models & Migrations:** `User`, `Organisation`, `Membership` (`VALID_ROLES`), `OrganisationInvite`, `AuditLog`, and Alembic revisions `001`–`006`.
- **Services & RBAC:** `OrganisationService`, `AuditService`, and `dependencies.py` (`get_current_user`, `require_role`).
- **API & Rate Limiting:** `app/api/v1/organisations.py` and `app/core/rate_limit.py` (`auth_rate_limit_middleware`).
- **Configuration & Frontend:** `app/core/config.py`, `frontend/src/lib/api.ts`, `frontend/src/lib/auth.ts`, `frontend/src/types/index.ts`, and `frontend/src/app/(dashboard)/team/page.tsx`.

---

## 2. Root Cause of Previous Compatibility Issue

- **Issue:** `requirements.txt` previously pinned `sqlalchemy==2.0.49`, while the runtime is Python 3.14.4. SQLAlchemy 2.0.x used `FastIntFlag` (a custom `IntFlag` subclass) in `sqlalchemy/sql/compiler.py`, which failed under Python 3.14's `enum.IntFlag` canonical symbol checks (`TypeError: Can't replace canonical symbol for '__firstlineno__'`).
- **Resolution:** Verified SQLAlchemy `2.1.9` is installed and compatible with Python 3.14.4 across all models and tests. Replaced the unrestricted `sqlalchemy>=2.1.9` pin with the reproducible pin `sqlalchemy==2.1.9` in `backend/requirements.txt`.

---

## 3. Files Changed

### Backend — Modified
| File | Summary of Changes |
|---|---|
| `backend/requirements.txt` | Pinned `sqlalchemy==2.1.9` for reproducible builds |
| `backend/.env.example` | Added `EMAIL_PROVIDER`, `SMTP_*`, `FRONTEND_URL`, `INVITE_EXPIRE_DAYS` |
| `backend/app/core/config.py` | Added email delivery, frontend URL, and invite expiry settings |
| `backend/app/core/rate_limit.py` | Extended `auth_rate_limit_middleware` to cover `/invites` and `/invite` routes |
| `backend/app/models/membership.py` | Added `"auditor"` to `VALID_ROLES` |
| `backend/app/models/organisation_invite.py` | Added `invited_by_id`, `is_revoked`, org/email indexes, and `INVITE_ALLOWED_ROLES` |
| `backend/app/schemas/membership.py` | Added role validation on `InviteRequest`, `InviteResponse` (with computed `status`, no token), `InviteCreateResponse` (with `email_sent`), and `AcceptInviteResponse` |
| `backend/app/services/organisation_service.py` | Switched to SHA-256 hashed token storage (`_hash_token`), added `list_invites`, `revoke_invite`, `resend_invite` (token rotation), `get_invite_by_raw_token`, role validation, and `AuditService` logging for create/accept/revoke/resend |
| `backend/app/api/v1/organisations.py` | Added `POST /{org_id}/invites`, `GET /{org_id}/invites`, `DELETE /{org_id}/invites/{invite_id}`, `POST /{org_id}/invites/{invite_id}/resend`, `GET /invites/preview`, updated `POST /invites/accept`, and preserved backward-compatible `/invite` alias |

### Backend — New
| File | Purpose |
|---|---|
| `backend/alembic/versions/007_invite_hashed_tokens.py` | Migration adding `invited_by_id`, `is_revoked`, and indexes on `organisation_invites` |
| `backend/app/core/email.py` | Email provider abstraction (`BaseEmailProvider`, `ConsoleEmailProvider`, `SmtpEmailProvider`) |
| `backend/tests/test_invitations.py` | 16 integration tests for invitation creation, RBAC, tenant isolation, expiry, reuse, revocation, rotation, and audit logging |

### Frontend — Modified & New
| File | Summary of Changes |
|---|---|
| `frontend/src/types/index.ts` | Added `'auditor'` to `Role` and added `OrganisationInvite`, `InviteCreateResponse`, `InvitePreview` |
| `frontend/src/lib/auth.ts` | Added `auditor: 'Auditor'` to `ROLE_DISPLAY_NAMES` |
| `frontend/src/lib/api.ts` | Updated `orgApi.inviteMember` and added `listInvites`, `revokeInvite`, `resendInvite`, `previewInvite`, `acceptInvite` |
| `frontend/src/app/(dashboard)/team/page.tsx` | Added Invite Member dialog (email, role selector, delivery confirmation, copyable link) and Invitations table (status badge, expiry, Resend, Revoke) |
| `frontend/src/app/invite/accept/page.tsx` | New invitation acceptance page with token preview, auth check, and join flow |

### Documentation — New
| File | Purpose |
|---|---|
| `docs/phase4-stabilisation-report.md` | Part A stabilisation audit and SQLAlchemy root-cause report |
| `docs/phase4-milestone1-report.md` | This Milestone 1 report |

---

## 4. Database Migrations

- **Revision `007`** (`backend/alembic/versions/007_invite_hashed_tokens.py`, `down_revision = "006"`):
  - Adds `invited_by_id` (`UUID`, FK `users.id`, `ON DELETE SET NULL`, nullable) to `organisation_invites`.
  - Adds `is_revoked` (`Boolean`, `NOT NULL`, `server_default="false"`) to `organisation_invites`.
  - Creates indexes `ix_organisation_invites_organisation_id` and `ix_organisation_invites_email`.

---

## 5. API Endpoints

| Method | Path | Auth / RBAC | Description |
|---|---|---|---|
| `POST` | `/api/v1/organisations/{org_id}/invites` | `owner`, `super_admin`, `admission_manager` | Create invite, store SHA-256 hash, send email via provider, record audit log |
| `GET` | `/api/v1/organisations/{org_id}/invites` | Any active org member | List invites with computed `status` (`pending`, `accepted`, `revoked`, `expired`) |
| `DELETE` | `/api/v1/organisations/{org_id}/invites/{invite_id}` | `owner`, `super_admin`, `admission_manager` | Revoke pending invitation and record audit log |
| `POST` | `/api/v1/organisations/{org_id}/invites/{invite_id}/resend` | `owner`, `super_admin`, `admission_manager` | Revoke old token, issue new token (rotation), resend email, record audit log |
| `GET` | `/api/v1/organisations/invites/preview?token=...` | Public (token-gated) | Preview org name, role, invited email, and expiry before login/acceptance |
| `POST` | `/api/v1/organisations/invites/accept` | Authenticated user | Hash incoming token, validate expiry/revocation/reuse, create membership, record audit log |

---

## 6. Frontend Functionality

- **Team Page (`/team`):**
  - **Invite Member Dialog:** Email input, role selector (`counsellor`, `admission_manager`, `auditor`, `viewer`), submission loading state, delivery confirmation message, and copyable acceptance URL.
  - **Invitations Table:** Displays email, role badge, status badge (`Pending`, `Accepted`, `Revoked`, `Expired`), expiry date, **Resend** action (rotates token), and **Revoke** action.
- **Accept Page (`/invite/accept`):**
  - Reads `?token=...`, previews invitation details via `GET /organisations/invites/preview`, shows sign-in/register links when unauthenticated, and lets authenticated users accept and join the organisation.

---

## 7. Security Controls

- **Hashed Token Storage:** Raw tokens are generated with `secrets.token_urlsafe(32)`; only `hashlib.sha256(raw_token)` is stored in `organisation_invites.token`.
- **Single-Use & Expiry Enforcement:** `accept_invite` rejects revoked (`409`), already-used (`409`), and expired (`409`) tokens.
- **Safe Token Rotation:** Creating a new invite for an email with an active pending invite or calling `resend` automatically revokes the previous token.
- **Server-Side RBAC & Tenant Isolation:** Inviter permissions (`owner`, `super_admin`, `admission_manager`) and organisation membership are verified server-side from JWT `current_user.id` and `org_id`.
- **Rate Limiting:** `auth_rate_limit_middleware` enforces sliding-window limits on `/invites` and `/invite` routes in non-testing environments.
- **Audit Trail:** `AuditService` logs `invite_created`, `invite_accepted`, `invite_revoked`, and `invite_resent` without storing raw tokens.
- **Email Delivery Honesty:** `InviteCreateResponse.email_sent` reflects actual provider confirmation (`ConsoleEmailProvider` in dev, `SmtpEmailProvider` in prod), and `ConsoleEmailProvider` redacts URLs if `ENVIRONMENT=production`.

---

## 8. Tests Executed & Actual Results

### Backend (`cd backend ; python -m pytest tests/ -v --tb=short`)
- **Result:** **92 passed in 27.27s** (exit code `0`)
- Includes all 76 baseline tests + 16 new tests in `tests/test_invitations.py` covering:
  - Owner and `admission_manager` invitation creation + DB hash verification
  - `counsellor` and unauthenticated rejection (`403` / `401`)
  - Cross-tenant invitation rejection (`403`)
  - Invalid role rejection (`422`)
  - Token preview & valid acceptance
  - Invalid (`404`), expired (`409`), reused (`409`), and revoked (`409`) tokens
  - Revocation and resend token rotation (old token invalidated)
  - Listing invites without exposing token hashes
  - Role assignment verification (`counsellor`, `auditor`, `admission_manager`)
  - Audit log entries recorded for create, resend, accept, and revoke

### Frontend (`cd frontend ; npm run type-check ; npm test ; npm run lint ; npm run build`)
- `npm run type-check` (`tsc --noEmit`): **0 errors** (exit code `0`)
- `npm test` (`vitest run`): **4 passed (1 file)** (exit code `0`)
- `npm run lint` (`next lint`): **0 errors** (5 pre-existing `react-hooks/exhaustive-deps` warnings in unrelated dashboard pages)
- `npm run build` (`next build`): **16/16 routes compiled** including `/invite/accept` (exit code `0`)

---

## 9. Remaining Issues

- Existing pre-existing `react-hooks/exhaustive-deps` ESLint warnings in 5 dashboard pages (`ai-assistant`, `follow-ups`, `leads`, `pipeline`, `recovery`) remain untouched per working rules.
- Email acceptance currently allows any authenticated user with a valid token to accept; enforcing strict email-match between logged-in user and `invite.email` can be added if required by institutional policy.
- All Phase 2, Phase 3, and Phase 4 Milestone 1 changes remain **uncommitted** awaiting explicit approval.
