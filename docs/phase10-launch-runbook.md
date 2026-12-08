# LeadPilot AI — Phase 10 Production Launch Runbook
**Date:** 2026-12-08  
**Precondition:** Execute only after Milestone 10.4 approval and staging validation pass.

1. Provision managed PostgreSQL 16 (`?ssl=require`), Render/Railway backend (`target: production`), Vercel frontend, and SMTP relay.
2. Set production secrets (`SECRET_KEY`, `DATABASE_URL`, `DATABASE_URL_SYNC`, `SMTP_*`, `AI_API_KEY`, `ENVIRONMENT=production`, `CORS_ORIGINS`, `FRONTEND_URL`).
3. Run `alembic upgrade head` → verify `009 (head)`.
4. Deploy backend container & frontend; verify `GET /health` (`200 ok`) and `GET /ready` (`200 ready`).
5. Run smoke checks (registration, login, tenant isolation, lead workflow, seat/AI limits, backup snapshot).
