# LeadPilot AI

> **AI-Powered Admission Recovery & Conversion Intelligence SaaS for Indian Educational Institutions**  
> Developed by **Ethicbids Technologies**

---

## Tech Stack

- **Frontend:** Next.js 15 (`15.5.29`), React 19, TypeScript, Tailwind CSS
- **Backend:** FastAPI, Python 3.14.4, SQLAlchemy 2.1.9, Alembic (`001` → `010`)
- **Database:** PostgreSQL 16 (`asyncpg` for runtime, `psycopg2` for Alembic migrations; `aiosqlite` for isolated unit/integration tests)
- **Auth & Security:** HS256 JWT (access + refresh), bcrypt password hashing, active user/membership verification, RBAC (`owner`, `admission_manager`, `counsellor`, `auditor`, `viewer`), auth/invite rate limiting, security headers
- **Email & AI:** Configurable email provider (`console` / `smtp` / `resend` with persisted per-operation `Idempotency-Key` and bounded retries), pluggable AI provider (`mock` / `anthropic`) with mandatory human approval and opt-out enforcement

---

## Implemented Modules

- **Auth & Multi-Tenant Organisations:** Registration, login, token refresh, tenant-scoped APIs
- **Team & Email Invitations:** SHA-256 hashed invite tokens, expiry, revocation, resend token rotation, Resend `Idempotency-Key` persistence, delivery status tracking, role changes, activation/deactivation, last-owner protection
- **Lead Management & Pipeline:** CRUD, CSV import (5 MB size limit, UTF-8/Latin-1, duplicate detection), 11-stage Kanban pipeline, `/leads/[id]` dossier, activity timeline
- **Follow-ups & Notifications:** Scheduled follow-ups, overdue escalation sweep, deduplicated in-app notifications & preferences
- **Recovery Intelligence & AI Assistant:** Deterministic explainable recovery scoring, prioritized recovery queue, English / Tamil / Bilingual draft generation with mandatory human review and opt-out enforcement
- **Analytics, Settings & Subscription Quotas:** Executive & counsellor reports, Starter/Growth/Business lead/seat/AI quotas, institution branding/courses/SLA settings, CSV/JSON data export (formula-sanitized)

---

## Quick Local Setup

See [backend/README.md](file:///e:/ethic%20ai/backend/README.md) and [frontend/README.md](file:///e:/ethic%20ai/frontend/README.md) for full details and troubleshooting.

### 1. Database (PostgreSQL 16)
Start PostgreSQL 16 (via Docker Compose or local PostgreSQL installation):
```bash
docker compose up -d postgres
```

### 2. Backend
```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m alembic upgrade head
python -m app.scripts.seed_data   # Optional synthetic demo institution
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend
```bash
cd frontend
cp .env.example .env.local
npm ci
npm run dev
```

Access the application at `http://localhost:3000` (API docs at `http://localhost:8000/docs` in development).

### 4. Verification Commands
```bash
# Backend
cd backend && python -m pytest tests/ -v --tb=short
cd backend && python -m alembic heads
cd backend && python -m app.scripts.verify_system
cd backend && python -m pip check

# Frontend
cd frontend && npm run type-check && npm test && npm run lint && npm run build
```

---

## Documentation Index

- [Implementation Audit](file:///e:/ethic%20ai/docs/product-readiness/IMPLEMENTATION_AUDIT.md)
- [Final Product Readiness Report](file:///e:/ethic%20ai/docs/product-readiness/FINAL_PRODUCT_READINESS_REPORT.md)
- [Staging Security & Compatibility Review](file:///e:/ethic%20ai/docs/staging/STAGING_SECURITY_COMPATIBILITY_REVIEW.md)
- [Staging Architecture](file:///e:/ethic%20ai/docs/staging/staging-architecture.md)
- [Staging Environment Variables](file:///e:/ethic%20ai/docs/staging/staging-environment-variables.md)
- [Staging Migration Runbook](file:///e:/ethic%20ai/docs/staging/staging-migration-runbook.md)
- [Architecture](file:///e:/ethic%20ai/docs/architecture.md)
- [Database Operations](file:///e:/ethic%20ai/docs/database-operations.md)
