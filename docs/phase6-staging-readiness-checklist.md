# LeadPilot AI — Phase 6 Staging Readiness Checklist
**Date:** 2026-12-08

| # | Area | Check Item | Status | Notes |
|---|---|---|---|---|
| 1 | Repository Integrity | `master` matches `origin/master` (`158b5ca`), clean prior to Phase 6 | **PASS** | Verified via `git rev-parse` & `git status` |
| 2 | GitHub Actions (Frontend) | `npm ci`, `type-check`, `vitest`, `lint`, `build` on GitHub | **PASS** | Run `47993425188` succeeded remotely |
| 3 | GitHub Actions (Backend) | `pip install -r requirements.txt`, `pytest`, `alembic`, `verify_system` on GitHub | **FAIL** | Failed at `Install dependencies` due to stale `requirements.txt` pins; fixed locally, awaiting approval to push |
| 4 | Secret Audit | Tracked files & full git history scanned | **PASS** | `HISTORY_SCAN_CLEAN` (0 exposed credentials); Gitleaks CLI not installed locally |
| 5 | Dependency Audit | `pip check` & `npm ci` lockfile consistency | **PASS** | `pip check`: no broken requirements; `requirements.txt` synced to installed Python 3.14 versions |
| 6 | Database Readiness | PostgreSQL 16 `alembic upgrade head`, schema verify, `pg_dump`/restore | **NOT TESTED** | No live PostgreSQL server in local sandbox; SQLite tests pass (`107/107`) |
| 7 | Email Readiness | Live SMTP delivery to test mailbox with SPF/DKIM/DMARC | **NOT TESTED** | Mocked SMTP retry & failure handling pass locally; live mailbox test pending staging |
| 8 | Security | JWT revocation, RBAC, IDOR, SQLi, CSV formula injection, opt-out | **PASS** | Verified locally (`107/107` backend tests) |
| 9 | Deployment | Dockerfile, `.env.example` templates, `/health`, `/ready`, docs | **PASS** | Ready for staging provisioning |
| 10 | Backup & Restore | Documented `pg_dump` / `pg_restore` procedure | **NOT TESTED** | Commands prepared in `docs/phase6-postgresql-staging-guide.md` |
| 11 | Monitoring | `X-Request-ID`, structured logging, `/health` & `/ready` probes | **PASS** | External uptime monitor to be attached on staging |
| 12 | Pilot Readiness | Staging live DB + live SMTP + green GitHub Backend CI | **BLOCKED** | Blocked pending: (1) push `requirements.txt` fix for Backend CI, (2) live PG & SMTP staging runs |
