# Render Backend Setup Guide
1. Connect `https://github.com/ethicbids-tech/Lead-Pilot-AI` (`master`) in Render using [render.yaml](file:///e:/ethic%20ai/render.yaml).
2. Service config: `runtime: docker`, `dockerfilePath: ./backend/Dockerfile`, `dockerContext: ./backend`, `healthCheckPath: /health`, `autoDeploy: false`.
3. `Dockerfile` binds `0.0.0.0:${PORT:-8000}` (`WEB_CONCURRENCY=1` default for 512MB RAM).
4. Set all secret env vars (`DATABASE_URL`, `DATABASE_URL_SYNC`, `SECRET_KEY`, `CORS_ORIGINS`, `FRONTEND_URL`, `RESEND_API_KEY`, `RESEND_FROM_ADDRESS`) in Render Dashboard (**never** in Git).
5. Run migrations manually via [staging-migration-runbook.md](file:///e:/ethic%20ai/docs/staging/staging-migration-runbook.md) before testing `/ready`.
