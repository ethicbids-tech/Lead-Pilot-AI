# LeadPilot AI — Staging Integration Security and Compatibility Review

**Date:** 2026-12-08  
**Repository:** `E:\ethic ai`  
**Verified Baseline Commit:** `8af04f062c712c1adabdeb2128ca9f358b044d0c` (`master`)  
**Scope:** Focused pre-commit technical audit and targeted fixes for Render + Supabase PostgreSQL 16 + Vercel + Resend staging integration. No cloud resources were created, deployed, or modified, and no Git commit or push was performed.

---

## 1. Confirmed Issues & Targeted Fixes Made

### 1.1 Resend Retry Duplicate-Delivery Risk (Fixed)
- **Finding:** `ResendEmailProvider.send_invitation` in `backend/app/core/email.py` retries up to 3 times on `429`, `5xx`, or transport exceptions (`httpx.ReadTimeout`, etc.). Retrying without an `Idempotency-Key` header could deliver duplicate invitation emails, and coupling the key to `invite-{invite.id}` risks reusing the same key across distinct logical email-send operations.
- **Fix:**
  - Added persisted `delivery_idempotency_key` (`String(128)`, nullable) to `OrganisationInvite` (`backend/app/models/organisation_invite.py`) and Alembic migration `010_invite_delivery_idempotency_key.py`.
  - Updated `OrganisationService.invite_member` and `OrganisationService.resend_invite` (`backend/app/services/organisation_service.py`) to generate a distinct per-operation key (`invite-send-<uuid>` for initial invite, `invite-resend-<uuid>` for resend) and persist it before dispatch.
  - Added optional `idempotency_key: str | None = None` to `BaseEmailProvider.send_invitation` (and all subclasses) and `_dispatch_invite_email` in `backend/app/api/v1/organisations.py`, passing `invite.delivery_idempotency_key` / `new_invite.delivery_idempotency_key`. `ResendEmailProvider` sets `"Idempotency-Key": idempotency_key` on `POST https://api.resend.com/emails`.
  - Added `test_23_resend_idempotency_keys_across_invite_resend_and_retries` and `test_24_persisted_delivery_idempotency_key_survives_restart_retry` in `backend/tests/test_invitations.py`.

### 1.2 FastAPI Shutdown Connection Pool Cleanup (Fixed)
- **Finding:** `backend/app/main.py` `lifespan` logged shutdown but did not call `await async_engine.dispose()`, leaving pooled `asyncpg` connections to Supabase Session Pooler to rely on process exit rather than explicit graceful disposal.
- **Fix:** Added `from app.core.database import async_engine` and `await async_engine.dispose()` after `yield` in `lifespan` (`backend/app/main.py`).

### 1.3 Staging Documentation Alignment (Fixed)
- **Finding:** `docs/staging/staging-environment-variables.md` documented `CORS_ORIGINS` as a JSON array (`["https://..."]`), whereas `backend/app/core/config.py` (`cors_origins_list`) parses comma-separated strings (`self.CORS_ORIGINS.split(",")`). It also listed `AI_PROVIDER=rule_based`, whereas `render.yaml` specifies `mock` (which `backend/app/core/ai/factory.py` handles cleanly by returning `MockProvider`).
- **Fix:** Updated `docs/staging/staging-environment-variables.md` to match `config.py` (comma-separated `CORS_ORIGINS`) and `render.yaml` (`AI_PROVIDER=mock`).

### 1.4 Test Suite Type Annotations (Fixed)
- **Finding:** `backend/tests/test_invitations.py` had missing parameter, return, and generic `dict` type annotations flagged by Pyrefly (`unannotated-return`, `implicit-any-parameter`, `implicit-any-type-argument`), and `FailingProvider.send_invitation` lacked `idempotency_key: str | None = None`.
- **Fix:** Added explicit `-> None`, `dict[str, Any]`, `dict[str, str]`, `AsyncSession`, `pytest.MonkeyPatch`, and helper parameter/return annotations across `backend/tests/test_invitations.py`.

---

## 2. Detailed Domain Audit Results

### 2.1 Task 1 — npm Production Security Advisories (`npm audit --omit=dev`)
`npm audit --omit=dev` exited with code `1` and reported **3 vulnerabilities** (`0` critical, `2` high, `1` moderate) across `220` production dependencies (`641` total):

| Package | Installed Version | Dependency Path | Advisories (GHSA / CWE / Severity) | Vulnerable Range | Patched / Fix Available | Production Exposure & Disposition |
| --- | --- | --- | --- | --- | --- | --- |
| `postcss` | `8.4.31` (nested under `next`) | `next@15.5.29 > postcss@8.4.31` | **GHSA-qx2v-qp2m-jg93** (CWE-79, Mod), **GHSA-6g55-p6wh-862q** (CWE-22/200, High), **GHSA-fxqj-rqcc-2cmp** (CWE-22/200, Mod), **GHSA-r28c-9q8g-f849** (CWE-22, High) | `<=8.5.22` | `next@16.5.1` (`isSemVerMajor: true`) | Top-level `postcss` is already `8.5.33`; only `next@15.5.29`'s bundled `postcss@8.4.31` is flagged. PostCSS runs during build/CSS compilation, not on untrusted user CSS in production. Upgrading to Next.js 16 is a breaking major upgrade and not approved. **Accepted residual risk.** |
| `next` | `15.5.29` | `next@15.5.29` | Transitive solely via `postcss` above (reported as `moderate` on `next`) | `9.3.4-canary.0 - 16.3.0-preview.10` | `next@16.5.1` (`isSemVerMajor: true`) | Same as above; Next.js 15.5.29 is retained without `--force` or major v16 upgrade. |
| `zod` | `3.25.76` | Direct `zod@^3.23.8` | **GHSA-mrhx-c7xc-m3w5** (CWE-770, High — memory exhaustion on oversized constrained collections) | `<4.6.6` | `zod@4.6.7` (`isSemVerMajor: true`) | Used for client-side form validation (`@hookform/resolvers@^3.9.1`, which targets Zod v3). Upgrading to Zod v4 is a breaking major change. **Accepted residual risk.** |

No `package.json` or `package-lock.json` modifications were made.

### 2.2 Task 2 — Resend Provider Verification
- **Factory & Selection:** `get_email_provider()` in `backend/app/core/email.py` inspects `settings.EMAIL_PROVIDER.lower()` and instantiates `ResendEmailProvider()` when `"resend"` is configured.
- **Request & Auth:** Sends `POST https://api.resend.com/emails` with `Authorization: Bearer <RESEND_API_KEY>`, `Content-Type: application/json`, `Idempotency-Key: invite-send-<uuid>` (or `invite-resend-<uuid>`), and JSON body `{"from", "to": [to_email], "subject", "html", "text"}`.
- **Retry & Persistence:** Retries up to 3 times (`0.2 * attempt` s backoff) on `429`, `5xx`, or transport exceptions; fails fast on non-429 `4xx`. `organisations.py` commits the `OrganisationInvite` row before dispatch and calls `svc.mark_invite_delivery(invite.id, email_sent, delivery_err)` afterwards.
- **Secret Redaction:** `RESEND_API_KEY` and `accept_url` are never logged by `ResendEmailProvider`; `ConsoleEmailProvider` redacts `accept_url` outside `development`/`testing`.

### 2.3 Task 3 — Render and Docker
- `backend/Dockerfile` Stage 4 (`production`) uses exec-form shell `CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers ${WEB_CONCURRENCY:-1}"]`, ensuring runtime `${PORT}` expansion, `0.0.0.0` binding, configurable worker count, and non-root `appuser` execution.
- `render.yaml` defines `type: web`, `runtime: docker`, `dockerfilePath: ./backend/Dockerfile`, `dockerContext: ./backend`, `plan: free`, `region: singapore`, `autoDeploy: false`, `healthCheckPath: /health`, `SECRET_KEY` (`generateValue: true`), and `sync: false` for all external secrets. No `startCommand` or `preDeployCommand` overrides are present.

### 2.4 Task 4 — Supabase PostgreSQL 16 and Alembic
- **Drivers:** `asyncpg==0.31.0` and `psycopg2==2.9.12` (`psycopg2-binary==2.9.12`) are installed and importable.
- **URL Separation & Normalization:** `config.py` separates `async_database_url` (`postgresql+asyncpg://`, stripping `sslmode=require`/`ssl=require`) from `sync_database_url` (`postgresql+psycopg2://`).
- **TLS & Pooling:** `database.py` passes `ssl="require"` in `connect_args` for `asyncpg` when `DB_SSL_REQUIRE=true` or `sslmode=require` is present, with `pool_pre_ping=True`, `pool_size=5`, `max_overflow=10`, `pool_timeout=30`, `pool_recycle=1800`, and `async_engine.dispose()` on shutdown.
- **Alembic & Production Safety:** `backend/alembic/env.py` imports `from app.models import Base` (registering all models) and uses `settings.sync_database_url` with `pool.NullPool`. `render.yaml` has no `preDeployCommand`, and `DATABASE_URL_SYNC` defaults to localhost, preventing accidental migrations against production.

### 2.5 Task 5 — Authentication and Cookies (`frontend/src/lib/auth.ts` & `api.ts`)
- **Storage Mechanism:** `storeTokens` writes `leadpilot_access_token` and `leadpilot_refresh_token` to **both** `js-cookie` (`Cookies.set(..., { secure: isHttps, sameSite: 'lax', expires: 1 | 7 })`) **and** `localStorage`.
- **Transport:** `frontend/src/lib/api.ts` reads tokens via `getStoredTokens()` and sends `Authorization: Bearer <accessToken>` on API requests.
- **Security Properties (Honest Assessment):**
  - `Secure`: `true` when `window.location.protocol === 'https:'` (staging/production on Vercel), `false` on local `http://localhost`.
  - `SameSite`: `'lax'`.
  - `HttpOnly`: **NOT `HttpOnly`** — both `js-cookie` and `localStorage` are accessible to client-side JavaScript (required by the current `apiClient` Bearer header and `parseJwt` implementation).
  - **CSRF vs. XSS:** CSRF on state-changing API endpoints is mitigated because the backend authenticates via the `Authorization: Bearer` header rather than ambient cookies; however, **XSS** could read tokens from `localStorage`/`document.cookie`. Migrating to backend-set `HttpOnly` cookies is a larger architectural change deferred beyond staging prep.

---

## 3. Full Regression Verification Results

### Backend & Docker (`e:\ethic ai\backend` & `e:\ethic ai`)
| Check | Command | Observed Result | Exit Code |
| --- | --- | --- | --- |
| Pytest suite | `python -m pytest tests/ -v --tb=short` | **113 passed** in `40.84s` (`0` failed, `0` skipped, `0` warnings) | `0` |
| Alembic heads | `python -m alembic heads` | `010 (head)` | `0` |
| System self-check | `python -m app.scripts.verify_system` | Security/JWT, Lead Scoring (`90/100`), Bilingual AI (EN/TA) passed | `0` |
| Pip dependency check | `python -m pip check` | `No broken requirements found.` | `0` |
| Docker Compose config | `docker compose config -q` | Valid syntax | `0` |
| Docker daemon / build | `docker info --format "{{.ServerVersion}}"` | Docker Desktop daemon not running (`dockerDesktopLinuxEngine` pipe not found); `docker build` skipped | `1` |

### Frontend (`e:\ethic ai\frontend`)
| Check | Command | Observed Result | Exit Code |
| --- | --- | --- | --- |
| Clean install | `npm ci` | `added 541 packages, and audited 542 packages` | `0` |
| TypeScript check | `npm run type-check` | `0` errors | `0` |
| Vitest suite | `npm test` | **4 passed (4)** in `src/__tests__/utils.test.ts` (`479ms`) | `0` |
| ESLint | `npm run lint` | `0` errors, `6` pre-existing `react-hooks/exhaustive-deps` warnings | `0` |
| Production build | `npm run build` | Compiled `15` app routes cleanly on `Next.js 15.5.29` | `0` |
| Production npm audit | `npm audit --omit=dev` | `3 vulnerabilities (1 moderate, 2 high)` (`0` critical) | `1` |

---

## 4. External Validation Requirements (Cannot Run Locally)

1. **Supabase PostgreSQL 16:** Verify `python -m alembic upgrade head` (`001`–`009`) over `DATABASE_URL_SYNC` and live `asyncpg` TLS (`ssl="require"`) queries via Session Pooler (`port 5432`).
2. **Docker Build:** Run `docker build -t leadpilot-backend ./backend` once Docker Desktop or Render builder runs.
3. **Render Staging Deploy:** Confirm `/health` (`200 OK`) and `/ready` (`200 OK`, DB connected), and verify `async_engine.dispose()` on graceful shutdown.
4. **Resend Live Delivery:** Verify custom domain `SPF`/`DKIM` records, send a test invite to a synthetic inbox, confirm `200`/`201` and `Idempotency-Key` acceptance.
5. **Vercel Staging Deploy:** Verify HTTPS cookies (`Secure` flag set in browser DevTools), CORS with Render backend, and obtain **Vercel Pro** approval before any commercial or pilot usage.

---

## 5. Git Change Summary (`git status --short`)

- **Modified:**
  - `backend/.env.staging.example`
  - `backend/Dockerfile`
  - `backend/alembic/env.py`
  - `backend/app/api/v1/organisations.py`
  - `backend/app/core/config.py`
  - `backend/app/core/database.py`
  - `backend/app/core/email.py`
  - `backend/app/main.py`
  - `backend/app/models/organisation_invite.py`
  - `backend/app/services/organisation_service.py`
  - `backend/tests/test_invitations.py`
  - `frontend/src/lib/auth.ts`
  - `render.yaml`
- **Untracked:**
  - `backend/alembic/versions/010_invite_delivery_idempotency_key.py`
  - `docs/staging/` (13 staging setup/runbook/review markdown files including this report)
  - `.snapshots/` (local workspace directory — exclude from staging commit unless intentionally tracked)

---

## 6. Commit Readiness Decision

**READY TO COMMIT** (pending user review of `git status` / `.snapshots/` exclusion).  
All local backend (`113/113`), migration (`010 (head)`), system self-check, dependency check, Docker Compose syntax, and frontend (`npm ci`, `type-check`, `vitest` `4/4`, `lint`, `build`) gates passed after the final edits. Remaining items are documented residual npm advisories requiring breaking major upgrades (`next@16` / `zod@4`) and external cloud validations requiring live provider provisioning.
