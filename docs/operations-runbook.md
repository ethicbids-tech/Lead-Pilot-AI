# LeadPilot AI — Operations Runbook
**Date:** 2026-12-08

---

## 1. Health & Readiness Probes

- **Liveness:** `GET /health` → `200 {"status":"ok","app":"LeadPilot AI"}`
- **Readiness:** `GET /ready` → `200 {"status":"ready","database":"connected"}` (returns `503` if PostgreSQL query `SELECT 1` fails).

---

## 2. Logging & Request Correlation

- Every HTTP response includes `X-Request-ID` (8-char correlation ID set by `request_id_middleware` in `backend/app/main.py`).
- Structured logs are emitted to stdout/stderr (`setup_logging()`).
- In production, `/docs`, `/redoc`, and `/openapi.json` are disabled, and startup logs emit security warnings if default `SECRET_KEY` or wildcard `CORS_ORIGINS` is detected.

---

## 3. Incident Diagnosis & Recovery

| Symptom | Diagnosis | Resolution |
|---|---|---|
| **`/ready` returns `503`** | PostgreSQL unreachable or pool exhausted | Check `DATABASE_URL`, PG service status, and active connections (`pg_stat_activity`). |
| **Invite shows `Email Failed`** | `SmtpEmailProvider` failed after 3 retries | Inspect backend logs for `SMTP attempt ... failed`; verify `SMTP_HOST`, `SMTP_PORT`, credentials, and firewall egress; click **Resend** in `/team` once resolved. |
| **500 errors on specific request** | Unhandled exception caught by `generic_exception_handler` | Filter backend logs by the client's `X-Request-ID` header. |
| **Bad migration or release** | Schema/app mismatch | Stop traffic, roll back container image to previous tag, and run `alembic downgrade -1` or restore from `pg_dump` (see `docs/database-operations.md`). |
