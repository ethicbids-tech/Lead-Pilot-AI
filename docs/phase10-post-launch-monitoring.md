# LeadPilot AI — Phase 10 Post-Launch 30-Day Monitoring Plan
**Date:** 2026-12-08

- **Availability & Readiness:** Poll `/health` and `/ready` every 1–5 minutes; alert on any `503` or timeout.
- **Error & Request Correlation:** Monitor `5xx` rate and trace failures via `X-Request-ID` in structured logs.
- **Database & Backups:** Monitor active connection pool usage (`pool_size=10`, `max_overflow=20`), daily `pg_dump` completion, and weekly `pg_restore` drill.
- **Security & Auth:** Monitor `401`/`403`/`429` spikes, `AuditLog` anomalies, and SMTP `delivery_status="failed"` alerts.
