# LeadPilot AI — Testing & QA Guide

## 1. Automated Test Suites
- **Backend Unit & Integration (`pytest`):** `114` tests across auth, RBAC, multi-tenancy, leads/CSV, invitations/idempotency (`24` tests), pipeline/follow-ups, recovery scoring & API, AI approval, notifications, reporting, and team/subscription.
- **CI Docker Layer Scanner (`scripts/test_ci_docker_layer_scan.py`):** `8` tests covering multi-layer archives, deleted lower-layer secrets, public CA exceptions, symlink/path normalization, and corrupt/missing tarballs.
- **CI PostgreSQL 16 Runtime Acceptance (`scripts/ci_pg_runtime_acceptance.py`):** `8` end-to-end assertions against the live containerized FastAPI app + PostgreSQL 16.
- **Frontend Unit & Build:** `tsc --noEmit`, `vitest run` (`4` tests), `next lint`, and `next build` (`15` app routes).
- **Playwright Browser E2E:** `9/9` synthetic journeys verified locally (`BROWSER_E2E_REPORT.md`).

## 2. Commands
```powershell
# Backend
cd backend ; python -m pytest tests/ -v --tb=short
python -m alembic heads
python -m app.scripts.verify_system

# CI Layer Scanner
python scripts/test_ci_docker_layer_scan.py

# Frontend
cd frontend ; npm run type-check ; npm test ; npm run lint ; npm run build
```
