# LeadPilot AI — Backend

FastAPI + SQLAlchemy 2.1.9 + Alembic (`001` → `010`) backend for LeadPilot AI.

## 1. Prerequisites
- Python `3.14.4` (or `3.12+`)
- PostgreSQL 16 (local instance or `docker compose up -d postgres`)

## 2. Virtual Environment & Dependencies
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

## 3. Environment Configuration
```bash
cp .env.example .env
```
For local development without an external AI key, set `AI_PROVIDER=mock` and `EMAIL_PROVIDER=console` in `backend/.env`.
Ensure `DATABASE_URL` (`postgresql+asyncpg://...`) and `DATABASE_URL_SYNC` (`postgresql+psycopg2://...`) point to your local PostgreSQL 16 database.

## 4. Database Migrations & Synthetic Seed Data
```bash
# Apply all migrations (001 through 010)
python -m alembic upgrade head

# Verify current revision
python -m alembic current

# Optional: seed synthetic Apex Institute demo data (refuses to run in production)
python -m app.scripts.seed_data
# Or use seed_demo (supports --reset for disposable dev DBs only):
python -m app.scripts.seed_demo
```

> **Warning:** Never run `--reset` against staging or production databases.

## 5. Run Local Development Server
```bash
uvicorn app.main:app --reload --port 8000
```
- Health check: `GET http://localhost:8000/health`
- Readiness check (DB): `GET http://localhost:8000/ready`
- Swagger UI (non-production): `http://localhost:8000/docs`

## 6. Verification & Tests
```bash
python -m pytest tests/ -v --tb=short
python -m alembic heads
python -m app.scripts.verify_system
python -m pip check
```

## 7. Troubleshooting
- **`asyncpg` SSL error on local Postgres:** Set `DB_SSL_REQUIRE=false` in `.env` for local non-TLS Postgres; set `DB_SSL_REQUIRE=true` for Supabase/staging.
- **Alembic `CREATE EXTENSION "uuid-ossp"` error:** Migrations `001`–`010` target PostgreSQL 16 (not SQLite). Ensure `DATABASE_URL_SYNC` points to PostgreSQL.
- **Port 8000 already in use:** Pass `--port 8001` and update `NEXT_PUBLIC_API_URL` in `frontend/.env.local`.
