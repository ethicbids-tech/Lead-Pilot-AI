# LeadPilot AI — Staging Validation Plan

> **Scope:** End-to-end verification steps to execute **after** staging infrastructure (Supabase, Render, Vercel, Resend) is provisioned. Local verification completed prior to provisioning is recorded in `STAGING_IMPLEMENTATION_PREPARATION_REPORT.md`.

## 1. Database & Migration Smoke Test (Supabase PostgreSQL 16)

1. Run `python -m alembic upgrade head` using `DATABASE_URL_SYNC`.
2. Verify `python -m alembic current` reports `009 (head)`.
3. Verify TLS is active on `asyncpg` pooler connection (`SELECT ssl_is_used();` if permitted, or check Render startup logs for clean DB connection).

## 2. Backend Health & Readiness (Render)

1. `GET https://<render-service>.onrender.com/health` -> `200 OK`, `{"status": "healthy"}`.
2. `GET https://<render-service>.onrender.com/ready` -> `200 OK` (verifies live Supabase Session Pooler query).
3. Confirm Render logs show no `SECRET_KEY`, `DATABASE_URL`, or `RESEND_API_KEY` values.

## 3. Authentication & Cookie Security (Vercel + Render)

1. Open `https://<vercel-app>.vercel.app` over HTTPS.
2. Register or log in with a synthetic test account.
3. Inspect browser cookies (`leadpilot_access_token`, `leadpilot_refresh_token`) in DevTools and confirm `Secure` flag is `true` and `SameSite` is `Lax`.
4. Verify CORS headers allow requests from the Vercel origin and reject unauthorized origins.

## 4. Transactional Email Delivery (Resend)

1. From an authenticated owner account, invite a synthetic test email address via `POST /api/v1/organisations/{org_id}/invites`.
2. Verify API returns `201 Created` with `email_sent: true`.
3. Confirm delivery in Resend dashboard logs and test accepting the invitation via the link to `FRONTEND_URL`.

## 5. Multi-Tenant & RBAC Regression

1. Create two synthetic organisations and verify cross-tenant lead/campaign/invite isolation (`403`/`404`).
2. Verify counsellor vs. owner permissions on invitation and billing/settings endpoints.
