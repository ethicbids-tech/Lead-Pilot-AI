# LeadPilot AI — Final Test Report
**Date:** 2026-12-08

| Suite | Exact Command | Environment | Count / Duration | Exit Code | Status |
|---|---|---|---|---|---|
| **Clean Venv Install** | `python -m venv ... && pip install --no-cache-dir -r backend/requirements.txt && pip check` | Windows / Python 3.14.4 | `18` pinned packages (`3m13s`) | `0` | **PASS** |
| **Backend Pytest** | `cd backend ; python -m pytest tests/ -v --tb=short` | Windows / SQLite `aiosqlite` | **108 / 108 passed** (`38.90s`) | `0` | **PASS** |
| **Alembic Head** | `cd backend ; python -m alembic heads` | Local | `009 (head)` | `0` | **PASS** |
| **System Self-Check** | `cd backend ; python -m app.scripts.verify_system` | Local | Security, Scoring, Bilingual AI | `0` | **PASS** |
| **Frontend Type-Check** | `cd frontend ; npm run type-check` | Windows / Node `v26.13.1` | `0` TS errors | `0` | **PASS** |
| **Frontend Unit Tests** | `cd frontend ; npm test` | Vitest `2.1.9` | **4 / 4 passed** (`504ms`) | `0` | **PASS** |
| **Frontend Lint** | `cd frontend ; npm run lint` | `next lint` | `0` errors, `6` hook warnings | `0` | **PASS** |
| **Frontend Build** | `cd frontend ; npm run build` | Next.js `15.1.0` | `17` routes compiled (`25s`) | `0` | **PASS** |
| **Docker Compose Config** | `docker compose config -q` | Docker CLI `29.5.3` | `0` warnings | `0` | **PASS** |
| **PostgreSQL 16 Live** | `alembic upgrade head` on PG 16 | No local PG daemon | — | — | **BLOCKED** |
| **Live SMTP Mailbox** | Send real invite email | No SMTP creds | — | — | **BLOCKED** |
