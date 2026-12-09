# LeadPilot AI — System Architecture

## 1. High-Level Topology

```mermaid
flowchart LR
    User["Institution Staff (Browser)"] -->|"HTTPS / Next.js 15"| FE["Frontend (Vercel / Next.js 15.5.29)"]
    FE -->|"REST JSON + Bearer JWT"| API["Backend API (Render Docker / FastAPI)"]
    API -->|"asyncpg (Session Pooler / TLS)"| DB["PostgreSQL 16 (Supabase)"]
    API -->|"Alembic psycopg2 (Direct)"| DB
    API -->|"HTTPS + Idempotency-Key"| Email["Email Adapter (Console / SMTP / Resend)"]
    API -->|"Adapter + Human Approval"| AI["AI Adapter (Mock / Anthropic)"]
```

## 2. Backend (`backend/app/`)
- **Entrypoint (`main.py`):** FastAPI `0.136.1`, lifespan shutdown disposing `async_engine`, request-ID middleware, security headers, outermost `CORSMiddleware`, `/health` and DB-backed `/ready`.
- **Core (`core/`):** `config.py` (`Settings` + URL normalization), `database.py` (`async_engine`, `sync_engine`), `security.py` (bcrypt + HS256 JWT), `email.py` (`ConsoleEmailProvider`, `SmtpEmailProvider`, `ResendEmailProvider`), `rate_limit.py`.
- **API Routers (`api/v1/`):** `auth`, `organisations`, `leads`, `pipeline`, `followups`, `recovery`, `ai`, `reports`, `notifications`, `users`.
- **Services (`services/`) & Models (`models/`):** Tenant-scoped business logic across `11` SQLAlchemy ORM models (`organisations`, `users`, `memberships`, `organisation_invites`, `leads`, `activities`, `followup_tasks`, `ai_generations`, `communication_templates`, `notifications`, `audit_logs`).

## 3. Frontend (`frontend/src/`)
- **Framework:** Next.js `15.5.29` (App Router), React `19`, TypeScript, Tailwind CSS (`15` application routes).
- **Client Integration:** `lib/api.ts` (typed REST client), `lib/auth.ts` (JWT session storage with HTTPS-aware `secure` cookie flag), `components/layout/shell.tsx` (client-mounted user hydration).
