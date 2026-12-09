# LeadPilot AI — Operations & Runbooks

## 1. Health, Readiness & Graceful Shutdown
- **Liveness:** `GET /health` -> `200 {"status": "ok", "version": "0.1.0"}`.
- **Readiness:** `GET /ready` -> executes `SELECT 1` against PostgreSQL (`200` connected, `503` disconnected).
- **Graceful Shutdown:** [Dockerfile](file:///e:/ethic%20ai/backend/Dockerfile#L70) uses `exec uvicorn ...` so `SIGTERM` triggers FastAPI lifespan shutdown (`await async_engine.dispose()`, logging `"LeadPilot AI shutting down"`).

## 2. Logging & Redaction
- Structured logging with `X-Request-ID` correlation (`backend/app/main.py`).
- Secrets, `SECRET_KEY`, database passwords, `RESEND_API_KEY`, raw invitation tokens, and `accept_url` values are never logged (`url=[REDACTED]` in `ConsoleEmailProvider`).

## 3. Backup, Restore & Rollback
- **Database Backup/Restore:** Use [pg_backup_restore.sh](file:///e:/ethic%20ai/scripts/pg_backup_restore.sh) against explicitly targeted non-production databases (`--dbname` required; refuses destructive defaults).
- **Migration Rollback:** Only downgrade explicitly on disposable or pre-backed-up databases (`python -m alembic downgrade -1` — `010 -> 009` verified on PostgreSQL `16.16`).
- **Deployment Rollback:** Re-deploy previous Render/Vercel build artifacts per [staging-migration-runbook.md](file:///e:/ethic%20ai/docs/staging/staging-migration-runbook.md).
