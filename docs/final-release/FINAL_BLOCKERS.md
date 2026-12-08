# Final Blockers
1. **Git Commit & Push Approval:** Needed to push `backend/requirements.txt`, `backend/app/main.py`, `docker-compose.yml`, `test_security_and_roles.py`, and release docs to GitHub `master` and verify green Backend CI.
2. **PostgreSQL 16 Staging Server:** Needed to run `alembic upgrade head`, `pg_dump`, and `pg_restore` against real PostgreSQL 16.
3. **Live SMTP Credentials & DNS:** Needed to validate real test-mailbox delivery (`SPF`/`DKIM`/`DMARC`).
4. **Frontend `npm audit` Advisories:** `12` advisories (`1` low, `3` moderate, `4` high, `4` critical) require breaking `--force` dependency upgrades (`vitest@5`, `zod@4`) in a controlled upgrade window.
5. **Legal & Commercial Approvals:** Indian legal counsel sign-off (DPDP Act 2023, ToS, DPA) and stakeholder approval for pilot outreach, paid hosting, and Razorpay activation.
