# LeadPilot AI — Hosted Staging Acceptance Report

**Date:** 2026-12-09  
**Status:** **NOT RUN (BLOCKED ON CLOUD PROVISIONING)**

Hosted staging URLs (`Vercel` frontend, `Render` backend, `Supabase` PG 16, `Resend` live domain) have not been provisioned yet. No synthetic tests were executed against live cloud infrastructure.

## Pending Hosted Acceptance Checklist (Ready Upon Provisioning)
1. `GET https://<backend>/health` -> `200 {"status": "ok"}` & `GET https://<backend>/ready` -> `200 {"database": "connected"}`
2. Supabase PG 16 `alembic upgrade head` (`010 (head)`) & TLS (`ssl="require"`)
3. HTTPS `HttpOnly` cookie + `X-CSRF-Token` + CORS (`withCredentials: true`) round-trip from Vercel staging URL
4. Registration, login, refresh rotation, logout revocation, RBAC, and cross-tenant `403` isolation
5. Lead CRUD, 5 MB CSV import, formula-sanitized export, follow-ups, Recovery Intelligence, AI human approval, and Resend `Idempotency-Key` delivery to designated test inbox
6. `scripts/pg_backup_restore.sh` backup/restore drill against disposable staging DB
