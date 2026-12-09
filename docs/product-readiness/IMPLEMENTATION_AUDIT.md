# LeadPilot AI — Implementation Audit (Phase 1)

**Date:** 2026-12-08  
**Repository:** `E:\ethic ai`  
**Base Commit:** `8af04f062c712c1adabdeb2128ca9f358b044d0c` (`master`)

---

## 1. Repository Inventory

- **Frontend Pages (`14` routes under `frontend/src/app/`):**
  - `/` (root redirect/landing), `/login`, `/register`, `/invite/accept`
  - `/dashboard`, `/leads`, `/leads/[id]`, `/pipeline`, `/follow-ups`, `/recovery`, `/ai-assistant`, `/reports`, `/team`, `/settings`
  - Layout: `shell.tsx`, `sidebar.tsx`, `header.tsx` (all navigation links and action handlers wired to real routes/APIs)
- **Frontend API Client (`frontend/src/lib/api.ts`):** `75` `apiClient` calls mapped 1-to-1 to backend `/api/v1/*` endpoints. Zero calls to nonexistent endpoints, zero `TODO`/`coming soon`/`alert()` stubs.
- **Backend API Routers (`10` modules, `79` endpoints under `backend/app/api/v1/`):**
  - `auth.py` (5), `users.py` (4), `organisations.py` (17), `leads.py` (10), `pipeline.py` (2), `followups.py` (7), `recovery.py` (15), `ai.py` (7), `notifications.py` (6), `reports.py` (6), plus `/health` & `/ready` in `main.py`.
- **Database Models (`11` models under `backend/app/models/`):**
  - `User`, `Organisation`, `Membership`, `OrganisationInvite`, `Lead`, `Activity`, `FollowupTask`, `AIGeneration` / `CommunicationTemplate`, `Notification`, `AuditLog`.
- **Migrations (`001` → `010` under `backend/alembic/versions/`):**
  - Linear chain from `001_initial_schema.py` through `010_invite_delivery_idempotency_key.py`.

---

## 2. Findings & Severity Classification

| ID | Severity | Area | Finding | Status |
| --- | --- | --- | --- | --- |
| **AUD-01** | **High** | Backend (`leads.py`) | `import_csv_leads` read the entire uploaded file into memory (`await file.read()`) without a size limit and called `file.filename.endswith(".csv")` without a `None`/case guard. | **FIXED** — Enforced 5 MB (`5 * 1024 * 1024` bytes) cap (`413` on overflow), `None`/case-insensitive `.csv` check, empty-file check (`400`), and added `test_csv_import_validation_and_size_limit`. |
| **AUD-02** | **High** | Operational Scripts (`seed_demo.py`) | `backend/app/scripts/seed_demo.py` crashed on import (`ImportError: OrganisationMember`, nonexistent `app.models.followup`, `settings.database_url`, `settings.environment`, `passlib` direct hash, invalid `"director"` role). | **FIXED** — Updated to `Membership`, `FollowupTask`, `AsyncSessionLocal`, `settings.ENVIRONMENT`, `hash_password`, and `"owner"` role; import verified. |
| **AUD-03** | **High** | Email / Resend (`organisations.py`, `organisation_service.py`) | Initial `Idempotency-Key` used `invite-{invite.id}` rather than a persisted per-operation key. | **FIXED** — Added persisted `delivery_idempotency_key` on `OrganisationInvite` + migration `010` (`invite-send-<uuid>` / `invite-resend-<uuid>`) + `test_23` & `test_24`. |
| **AUD-04** | **Medium** | Frontend Auth (`auth.ts`, `api.ts`) | JWT access and refresh tokens are stored in JS-accessible `js-cookie` (`secure: isHttps`, `sameSite: 'lax'`) and `localStorage` (NOT `HttpOnly`). Mitigates ambient-cookie CSRF via Bearer header, but leaves XSS token-read exposure. | **DOCUMENTED** — Deferred `HttpOnly` cookie migration beyond local/staging prep. |
| **AUD-05** | **Medium** | Frontend Dependencies (`npm audit --omit=dev`) | `3` production advisories remain: `postcss@8.4.31` (nested under `next@15.5.29`, 4 GHSAs), `next@15.5.29` (transitive via `postcss`), `zod@3.25.76` (GHSA-mrhx-c7xc-m3w5). All fixes require breaking major upgrades (`next@16.5.1`, `zod@4.6.7`). | **DOCUMENTED** — Accepted residual risk for staging; do not run `--force`. |
| **AUD-06** | **Medium** | Rate Limiting (`rate_limit.py`) | In-memory per-process sliding window (`10 req / 60s`). Resets on process restart and does not coordinate across multiple workers. | **DOCUMENTED** — Acceptable for single-worker staging (`WEB_CONCURRENCY=1`); move to Redis for multi-worker production. |
| **AUD-07** | **Low** | Commercial Features (`settings/page.tsx`) | Plan tier switching updates DB tier/quotas, but online payment gateway (Razorpay/Stripe) and self-serve password reset (`forgot-password` email flow) are not implemented; commercial billing is offline. | **DOCUMENTED** — Explicitly disclosed in UI and readiness report. |
| **AUD-08** | **Informational** | Local Dev Docs | Root `README.md` referenced `009` instead of `010` and lacked `backend/README.md` and `frontend/README.md`. | **FIXED** — Updated `README.md` and created `backend/README.md` and `frontend/README.md`. |
