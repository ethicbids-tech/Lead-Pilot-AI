# LeadPilot AI — Final Product Readiness Report

**Date:** 2026-12-08  
**Product:** LeadPilot AI (Ethicbids Technologies)  
**Repository:** `E:\ethic ai` (`master`, base commit `8af04f062c712c1adabdeb2128ca9f358b044d0c`)

---

## 1. Executive Summary

LeadPilot AI's core multi-tenant admissions CRM, follow-up engine, deterministic Recovery Intelligence, bilingual English/Tamil AI draft assistant (with mandatory human approval and opt-out enforcement), team invitation/RBAC subsystem, and staging compatibility layer have been audited, hardened, and verified locally.

- **Local QA Gates:** All **114** backend pytest tests pass (`0` failed, `0` warnings), `verify_system` and `pip check` pass, `alembic heads` is `010 (head)`, and frontend `type-check`, `vitest` (`4/4`), `lint` (`0` errors), and `next build` (`15` app routes on Next.js `15.5.29`) pass.
- **Commercial / Production Verdict:** **READY FOR CONTROLLED LOCAL DEMO & STAGING PROVISIONING — NOT YET PRODUCTION-READY.** Live PostgreSQL 16 migrations (`001` → `010`), Docker image builds, live Render/Vercel/Resend validation, **Vercel Pro** commercial licensing approval, and online payment/password-reset flows remain unverified or unimplemented.

---

## 2. Architecture Summary

- **Frontend:** Next.js `15.5.29` (App Router), React 19, TypeScript, Tailwind CSS (`14` pages, `75` `apiClient` methods in `frontend/src/lib/api.ts`).
- **Backend:** FastAPI, Python `3.14.4`, SQLAlchemy `2.1.9` (`asyncpg` runtime, `psycopg2` Alembic migrations), `79` API routes across `10` v1 routers plus `/health` and `/ready`.
- **Database:** PostgreSQL 16 target (`11` ORM models, Alembic `001` → `010`); isolated `aiosqlite` in-memory/temp execution for automated pytest runs.
- **Email & AI:** Pluggable `BaseEmailProvider` (`console` / `smtp` / `resend` with persisted per-operation `Idempotency-Key`) and `LLMProvider` (`mock` / `anthropic`).

---

## 3. Implemented Modules

1. **Authentication & Session Lifecycle:** Registration, login, JWT access/refresh tokens, `/auth/me`, logout, password change, account deactivation, in-memory auth/invite rate limiting.
2. **Multi-Tenant Organisations & RBAC:** Tenant-isolated queries/mutations, `owner`, `admission_manager`, `counsellor`, `auditor`, `viewer` roles, last-owner protection, Starter/Growth/Business quotas, JSON/CSV formula-sanitized export.
3. **Team Invitations:** SHA-256 hashed tokens, expiry, revocation, resend token rotation, delivery status persistence, and per-operation Resend `Idempotency-Key` (`invite-send-<uuid>` / `invite-resend-<uuid>`).
4. **Lead Management & Admissions Pipeline:** Lead CRUD, duplicate detection, counsellor assignment, 5 MB-capped CSV import, activity timeline, 11-stage Kanban pipeline.
5. **Follow-ups, Notifications & Audit Logs:** Scheduled tasks, overdue sweep, deduplicated in-app notifications & preferences, immutable audit log entries.
6. **Recovery Intelligence & AI Assistant:** Deterministic explainable scoring, recovery queue/dossier/analytics, English/Tamil/Bilingual draft generation with mandatory human approval and opt-out enforcement.

---

## 4. Fixed Defects

1. **CSV Upload DoS & Filename Edge Cases (`backend/app/api/v1/leads.py`):** Added 5 MB (`5 * 1024 * 1024` bytes) size cap (`413`), `None`/case-insensitive `.csv` validation, empty-file rejection (`400`), and `test_csv_import_validation_and_size_limit`.
2. **Broken Demo Seed Script (`backend/app/scripts/seed_demo.py`):** Fixed nonexistent `OrganisationMember` / `app.models.followup` imports, `settings.ENVIRONMENT` check, `hash_password` usage, `AsyncSessionLocal`, `"owner"` role, and lowercase `"growth"` plan; verified clean import.
3. **Persisted Per-Operation Resend Idempotency Keys (`organisation_invite.py`, `010_invite_delivery_idempotency_key.py`, `organisation_service.py`, `organisations.py`):** Separated initial invite (`invite-send-<uuid>`) and intentional resend (`invite-resend-<uuid>`) keys persisted on `OrganisationInvite` before email dispatch, with `test_23` and `test_24`.
4. **FastAPI Shutdown Pool Cleanup (`backend/app/main.py`):** Added `await async_engine.dispose()` on lifespan shutdown.
5. **Pyrefly Type Diagnostics (`organisations.py`, `test_invitations.py`):** Added explicit return/parameter/generic type annotations and `response_model=None` on `export_organisation_data`.
6. **Local Dev Documentation (`README.md`, `backend/README.md`, `frontend/README.md`):** Updated stack/migration references (`001` → `010`) and created dedicated backend/frontend setup & troubleshooting guides.

---

## 5. New Functionality

- `ResendEmailProvider` with bounded retry (`429`/`5xx`/network timeout) and persisted `Idempotency-Key` support.
- Supabase Session Pooler (`asyncpg` + `ssl="require"`) and Direct (`psycopg2`) URL normalization properties in `backend/app/core/config.py`.
- HTTPS-aware cookie `secure` flag in `frontend/src/lib/auth.ts`.
- Migration `010_invite_delivery_idempotency_key.py`.

---

## 6. Database and Migration Status

- **Alembic Head:** `010 (head)` (linear chain `001` → `010`).
- **Verified Locally:**
  - Offline PostgreSQL DDL (`alembic upgrade 009:010 --sql` and `downgrade 010:009 --sql`, exit `0`).
  - Disposable SQLite `009 -> 010 -> 009` upgrade/downgrade preserving existing `organisation_invites` rows (`nullable=True` verified, exit `0`).
- **Outstanding:** Fresh `001 -> 010` execution requires PostgreSQL 16 (`001_initial_schema.py` runs `CREATE EXTENSION IF NOT EXISTS "uuid-ossp"`). **NOT RUN** locally due to no local PostgreSQL or Docker daemon.

---

## 7. Backend Test Results

| Check | Command | Result | Exit Code |
| --- | --- | --- | --- |
| Full pytest suite | `python -m pytest tests/ -v --tb=short` | **114 passed** in `42.56s` (`0` failed, `0` skipped, `0` warnings) | `0` |
| Alembic heads | `python -m alembic heads` | `010 (head)` | `0` |
| System self-check | `python -m app.scripts.verify_system` | Security/JWT, Lead Scoring (`90/100`), Bilingual AI (EN/TA) passed | `0` |
| Dependency consistency | `python -m pip check` | `No broken requirements found.` | `0` |

---

## 8. Frontend Test Results

| Check | Command | Result | Exit Code |
| --- | --- | --- | --- |
| Clean install (prior run, lockfile unchanged) | `npm ci` | `added 541 packages, and audited 542 packages` | `0` |
| TypeScript check | `npm run type-check` | `0` errors | `0` |
| Vitest suite | `npm test` | **4 passed (4)** (`src/__tests__/utils.test.ts`) | `0` |
| ESLint | `npm run lint` | `0` errors, `6` pre-existing `react-hooks/exhaustive-deps` warnings | `0` |
| Production build | `npm run build` | Compiled `15` app routes (`Next.js 15.5.29`) | `0` |

---

## 9. Security Findings

- **Token Storage (`frontend/src/lib/auth.ts` & `api.ts`):** Tokens are stored in JS-accessible `js-cookie` (`secure: isHttps`, `sameSite: 'lax'`) and `localStorage` and sent via `Authorization: Bearer`. They are **NOT `HttpOnly`**. Ambient-cookie CSRF is mitigated on API calls, but XSS token-read risk remains unless migrated to backend-set `HttpOnly` cookies.
- **Rate Limiting (`backend/app/core/rate_limit.py`):** In-memory sliding window (`10 req / 60s`); suitable for single-worker staging (`WEB_CONCURRENCY=1`), but requires Redis for multi-worker horizontal scaling.
- **Data Protection:** bcrypt password hashing, SHA-256 invite token hashing, CSV formula injection sanitization, 5 MB CSV upload limit, non-dev invite URL redaction, and cross-tenant IDOR protections verified.

---

## 10. Dependency Audit Results

- **Backend:** `pip check` passed (`0` broken requirements). Python `pip-audit` is not installed locally.
- **Frontend (`npm audit --omit=dev`, exit `1`):** `3` production advisories (`0` critical, `2` high, `1` moderate):
  - `postcss@8.4.31` (`next@15.5.29 > postcss@8.4.31`): **GHSA-qx2v-qp2m-jg93**, **GHSA-6g55-p6wh-862q**, **GHSA-fxqj-rqcc-2cmp**, **GHSA-r28c-9q8g-f849** (fix requires breaking `next@16.5.1`; build-time CSS compilation only).
  - `next@15.5.29`: transitive via `postcss` above.
  - `zod@3.25.76`: **GHSA-mrhx-c7xc-m3w5** (fix requires breaking `zod@4.6.7`, incompatible with `@hookform/resolvers@^3.9.1`; client-side validation only).

---

## 11. Docker Status

- `docker compose config -q`: **PASS** (`COMPOSE_EXIT=0`).
- `docker build` / container startup: **NOT RUN** (Docker Desktop daemon not running locally: `dockerDesktopLinuxEngine` pipe not found).

---

## 12. Local Run Instructions

See [README.md](file:///e:/ethic%20ai/README.md), [backend/README.md](file:///e:/ethic%20ai/backend/README.md), and [frontend/README.md](file:///e:/ethic%20ai/frontend/README.md).

---

## 13. Staging Readiness

Staging configs (`render.yaml`, `backend/Dockerfile`, `backend/.env.staging.example`, `frontend/src/lib/auth.ts`) and all `13` guides in `docs/staging/` (including `STAGING_SECURITY_COMPATIBILITY_REVIEW.md`) are aligned with the implementation. Live execution against Render, Supabase PostgreSQL 16, Vercel, and Resend remains **NOT RUN**.

---

## 14. Known Limitations

1. Online payment gateway (Stripe/Razorpay) is not implemented; commercial billing is offline.
2. Self-serve password reset ("Forgot password" email flow) is not implemented; authenticated password change is implemented.
3. Auth tokens are JS-accessible (`js-cookie` + `localStorage`), not `HttpOnly`.
4. Rate limiting is in-memory per worker.
5. Vercel Hobby cannot be used for commercial SaaS; **Vercel Pro** is required for commercial/pilot rollout.

---

## 15. Outstanding Blockers

- No local PostgreSQL 16 server or Docker Desktop daemon to execute `001` → `010` migrations and live container smoke tests.
- No live Supabase, Render, Vercel, or Resend credentials/accounts provisioned locally.
- Breaking major upgrades (`next@16`, `zod@4`) required to clear the 3 remaining `npm audit --omit=dev` advisories.

---

## 16. Final Verification Matrix

| Area | Status |
| --- | --- |
| Backend | PASS |
| Frontend | PASS |
| Authentication | PASS |
| RBAC | PASS |
| Tenant isolation | PASS |
| Lead management | PASS |
| Follow-up management | PASS |
| Recovery Intelligence | PASS |
| AI integration | PASS |
| Email integration | PASS |
| PostgreSQL migrations | NOT RUN |
| Security | PASS |
| Dependency audit | FAIL |
| Docker | NOT RUN |
| Local run | PASS (SQLite dry-run: live `uvicorn`, `next start`, `seed_demo`, & full E2E journey passed) |
| Staging readiness | NOT RUN |

---

## 17. Recommended Next Steps

1. Review `git status --short` and commit the verified changes (excluding `.snapshots/`).
2. Provision Supabase PostgreSQL 16 and execute `python -m alembic upgrade head` (`001` → `010`) + `python -m app.scripts.seed_data` (synthetic data only).
3. Verify Resend sending domain (`SPF`/`DKIM`), deploy Render backend + Vercel frontend (with **Vercel Pro** approval for commercial/pilot use), and execute `docs/staging/staging-validation-plan.md`.
