# LeadPilot AI — Final Blockers & Required Actions
**Date:** 2026-12-08

## Blockers Requiring External Credentials / Approval
1. **Git Commit & Push Approval (Phase 11–21 files):** Uncommitted staging templates (`backend/.env.staging.example`, `frontend/.env.staging.example`, `render.yaml`), validation/backup scripts (`validate_postgres_staging.py`, `scripts/pg_backup_restore.sh`), and `docs/final-release/phase11–21*.md`.
2. **PostgreSQL 16 Staging Credentials:** Required to run `alembic upgrade head`, `validate_postgres_staging.py`, and `pg_backup_restore.sh`.
3. **Live SMTP Credentials & DNS (`SPF`/`DKIM`/`DMARC`):** Required for Phase 14 internal test-mailbox validation.
4. **Staging Hosting Accounts (Vercel + Render/Railway):** Required for Phase 15 live staging deployment.
5. **Frontend `npm audit` Window:** `12` advisories (`4` critical, `4` high) requiring breaking `--force` upgrades (`vitest@5`, `zod@4`).
6. **Legal & Commercial Approvals:** Indian legal counsel review (DPDP Act 2023, ToS, DPA) and stakeholder approval for pilot outreach, Razorpay activation, and production launch.
