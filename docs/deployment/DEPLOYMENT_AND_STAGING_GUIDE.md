# LeadPilot AI — Deployment & Staging Guide

## 1. Verified CI/CD Pipeline
- Workflow: [ci.yml](file:///e:/ethic%20ai/.github/workflows/ci.yml)
- Verified green on GitHub Actions Run [`48281702661`](https://github.com/ethicbids-tech/Lead-Pilot-AI/actions/runs/48281702661) (`Backend Tests & Migrations`, `Frontend Type-Check, Test, Lint & Build`, and `Docker Build & PostgreSQL 16 Runtime Acceptance`).

## 2. Staging Architecture & Provider Runbooks
All detailed provider setup, environment templates, migration steps, and cost/licensing gates are maintained in `docs/staging/`:
- [staging-architecture.md](file:///e:/ethic%20ai/docs/staging/staging-architecture.md)
- [render-backend-setup.md](file:///e:/ethic%20ai/docs/staging/render-backend-setup.md) (`render.yaml` + `backend/Dockerfile` with `exec uvicorn` for `SIGTERM` graceful shutdown)
- [supabase-postgresql-setup.md](file:///e:/ethic%20ai/docs/staging/supabase-postgresql-setup.md)
- [vercel-frontend-setup.md](file:///e:/ethic%20ai/docs/staging/vercel-frontend-setup.md) (**Vercel Pro** required for commercial SaaS)
- [resend-email-setup.md](file:///e:/ethic%20ai/docs/staging/resend-email-setup.md)
- [staging-migration-runbook.md](file:///e:/ethic%20ai/docs/staging/staging-migration-runbook.md)
- [staging-environment-variables.md](file:///e:/ethic%20ai/docs/staging/staging-environment-variables.md)
- [staging-validation-plan.md](file:///e:/ethic%20ai/docs/staging/staging-validation-plan.md)
