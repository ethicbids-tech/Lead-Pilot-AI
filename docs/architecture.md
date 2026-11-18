# LeadPilot AI — Technical Architecture

> **Version:** 0.1 · **Status:** Living Document · **Owner:** Engineering

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [Database Design](#2-database-design)
3. [Security Model](#3-security-model)
4. [LLM Provider Abstraction](#4-llm-provider-abstraction)
5. [API Design Principles](#5-api-design-principles)
6. [Deployment Architecture](#6-deployment-architecture)
7. [Architecture Decision Records](#7-architecture-decision-records)

---

## 1. System Overview

LeadPilot AI is a multi-tenant B2B SaaS application. Each **organisation** (college/institute) is a fully isolated tenant. All data access is enforced both at the application layer (FastAPI service logic) and at the database layer (PostgreSQL Row-Level Security policies).

```mermaid
flowchart TD
    Browser["Browser / Mobile App"] -->|HTTPS| CDN["CDN / Reverse Proxy\n(Nginx / Cloudflare)"]
    CDN -->|HTTP| FE["Next.js 15\nFrontend :3000"]
    FE -->|REST / JSON| API["FastAPI Backend :8000"]
    API -->|async SQLAlchemy| DB[("PostgreSQL 16\n(Supabase / self-hosted)")]
    API -->|aioredis| Cache["Redis 7\n(session / rate-limit / queue)"]
    API -->|HTTP| LLM["LLM Provider\n(Anthropic / OpenAI / Gemini)"]
    API -->|SMTP / API| Notify["Notification Services\n(Email · WhatsApp · SMS)"]
    Cache -->|Celery Worker| Worker["Celery Worker\n(AI tasks · email queues)"]
    Worker -->|async SQLAlchemy| DB
```

### Component Responsibilities

| Component | Technology | Responsibility |
|---|---|---|
| Frontend | Next.js 15 + TypeScript | Server-rendered UI, auth state, API client |
| Backend API | FastAPI 0.136 | Business logic, auth, tenant enforcement |
| Database | PostgreSQL 16 | Persistent storage, RLS policies |
| Cache / Queue | Redis 7 | Rate limiting, session tokens, Celery broker |
| Task Worker | Celery *(M3+)* | Async AI scoring, email sends |
| LLM Gateway | Pluggable *(M3+)* | AI lead scoring, follow-up drafting |

---

## 2. Database Design

### Design Decisions

- **UUID primary keys** — avoids enumeration attacks, works across distributed IDs.
- **UTC timestamps** — all `created_at` / `updated_at` stored in UTC; frontend converts to IST.
- **Soft-delete via `is_active`** — no hard deletes on user-facing records; enables audit trails.
- **JSONB for flexible fields** — `organisation.settings` stores plan-specific config without schema churn.
- **Supabase-hosted PostgreSQL** — managed backups, connection pooling (pgBouncer), built-in RLS UI.

### Entity Relationship (Milestone 1)

```mermaid
erDiagram
    organisations {
        uuid id PK
        string name
        string slug UK
        string plan
        jsonb settings
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }
    users {
        uuid id PK
        string email UK
        string full_name
        string hashed_password
        boolean is_verified
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }
    memberships {
        uuid id PK
        uuid organisation_id FK
        uuid user_id FK
        string role
        boolean is_active
        timestamptz created_at
    }
    organisation_invites {
        uuid id PK
        uuid organisation_id FK
        string email
        string role
        string token UK
        boolean is_used
        timestamptz expires_at
        timestamptz created_at
    }
    audit_logs {
        uuid id PK
        uuid organisation_id FK
        uuid user_id FK
        string action
        string resource_type
        uuid resource_id
        jsonb before_state
        jsonb after_state
        string ip_address
        timestamptz created_at
    }

    organisations ||--o{ memberships : "has"
    users ||--o{ memberships : "belongs to"
    organisations ||--o{ organisation_invites : "issues"
    organisations ||--o{ audit_logs : "generates"
    users ||--o{ audit_logs : "causes"
```

---

## 3. Security Model

### Tenant Isolation

Every authenticated request carries a JWT containing `sub` (user_id), `org` (organisation_id), and `role`. The backend enforces:

1. **Route-level**: `get_current_user` dependency extracts and validates the JWT.
2. **Service-level**: All DB queries filter by `organisation_id` from the token — never from client input.
3. **Database-level**: PostgreSQL RLS policies (future) add a defence-in-depth layer.

### RBAC Role Hierarchy

```
super_admin  →  full platform access (Ethicbids staff only)
owner        →  all org actions + billing
admission_manager → manage leads, pipeline, team
counsellor   →  own leads + tasks only
viewer       →  read-only access
```

### Password & Token Security

- Passwords hashed with **bcrypt** (cost factor 12) via passlib.
- Access tokens: **HS256 JWT**, 30-minute expiry.
- Refresh tokens: **HS256 JWT**, 7-day expiry, single-use rotation.
- Tokens are verified server-side; no session state stored (stateless API).

### RLS Policies (Supabase / PostgreSQL)

Applied at the DB level as a defence-in-depth measure. Each policy checks `current_setting('app.organisation_id')` set by the backend before executing queries.

```sql
-- Example: organisations table
CREATE POLICY tenant_isolation ON organisations
  FOR ALL TO authenticated
  USING (id = current_setting('app.organisation_id')::uuid);
```

---

## 4. LLM Provider Abstraction

The AI subsystem uses a **Strategy pattern** so the LLM provider is swappable via config:

```
app/
  services/
    ai/
      base.py          ← Abstract AIProvider interface
      anthropic.py     ← AnthropicProvider implementation
      openai.py        ← OpenAIProvider implementation (future)
      gemini.py        ← GeminiProvider implementation (future)
      factory.py       ← get_ai_provider() → returns configured provider
```

Configuration: `AI_PROVIDER=anthropic` and `AI_MODEL=claude-3-5-haiku-20241022` in `.env`.

---

## 5. API Design Principles

- **REST over HTTP/JSON** — resource-oriented URLs.
- **Versioned**: all routes under `/api/v1/`.
- **Consistent error envelope**:
  ```json
  { "detail": "Human-readable message", "code": "MACHINE_CODE", "field": "optional_field" }
  ```
- **Pagination**: cursor-based for large collections (`?cursor=<id>&limit=20`).
- **Idempotency**: `POST` endpoints that create resources return `409 Conflict` on duplicate.
- **OpenAPI**: auto-generated docs at `/docs` and `/redoc`.

---

## 6. Deployment Architecture

### Pilot / MVP (Single Server)

```
[Cloudflare] → [VPS: 4 vCPU / 8 GB RAM]
                ├── Nginx (reverse proxy + TLS termination)
                ├── Next.js (PM2 / Node process)
                ├── FastAPI (uvicorn, 2 workers)
                └── Redis (local)
              [Supabase Cloud] (PostgreSQL + backups)
```

### Cloud-Ready Path (Milestone 7+)

```
[Cloudflare] → [Load Balancer]
                ├── ECS / GKE: FastAPI containers (auto-scale)
                ├── ECS / GKE: Next.js containers
                ├── ECS: Celery workers
                └── ElastiCache / Redis Cloud
              [RDS Aurora / Supabase Pro] (PostgreSQL)
              [S3 / GCS] (file storage)
```

---

## 7. Architecture Decision Records

### ADR-001: FastAPI over Django REST Framework

**Status:** Accepted  
**Decision:** Use FastAPI for the backend API.  
**Rationale:** Native async support with `asyncio` aligns with our I/O-heavy workload (DB + LLM calls). Pydantic V2 gives us fast, type-safe validation. Auto-generated OpenAPI docs accelerate frontend integration.  
**Trade-off:** Smaller ecosystem than Django; we write more boilerplate (auth, admin).

---

### ADR-002: PostgreSQL with SQLAlchemy 2.0 (async)

**Status:** Accepted  
**Decision:** Use PostgreSQL via SQLAlchemy 2.0 async core/ORM.  
**Rationale:** SQLAlchemy 2.0's async API (`asyncpg` driver) gives full non-blocking DB access. PostgreSQL's JSONB, RLS, and UUID types are production-proven for multi-tenant SaaS.  
**Trade-off:** More complex than a simple ORM (e.g., Tortoise); team must understand async context carefully.

---

### ADR-003: Supabase for Managed PostgreSQL (Pilot)

**Status:** Accepted  
**Decision:** Use Supabase-hosted PostgreSQL for the pilot phase.  
**Rationale:** Managed backups, pgBouncer connection pooling, and built-in RLS policy UI reduce ops burden. Free tier covers pilot scale. Migrating to self-hosted or RDS later is straightforward (same PostgreSQL wire protocol).  
**Trade-off:** Supabase-specific tooling (dashboard, Auth SDK) not used — we bring our own auth to avoid vendor lock-in.

---

### ADR-004: JWT (Stateless) Authentication

**Status:** Accepted  
**Decision:** Use stateless JWT with access + refresh token rotation.  
**Rationale:** Stateless tokens scale horizontally without shared session storage. Short-lived access tokens (30 min) limit blast radius of token leakage. Refresh rotation enables revocation.  
**Trade-off:** Cannot instantly revoke access tokens; mitigated by short expiry and refresh token blacklist in Redis (Milestone 2).

---

### ADR-005: Next.js 15 App Router

**Status:** Accepted  
**Decision:** Use Next.js 15 with the App Router and React Server Components.  
**Rationale:** Server-side rendering improves initial load performance. The App Router's nested layouts suit our multi-tenant dashboard structure. TypeScript strict mode from day one.  
**Trade-off:** App Router is newer; some ecosystem libraries still target Pages Router. We mitigate with `'use client'` boundaries only where needed.

---

### ADR-006: Pluggable LLM Provider (Strategy Pattern)

**Status:** Accepted  
**Decision:** Abstract LLM calls behind a provider interface; default to Anthropic Claude 3.5 Haiku.  
**Rationale:** Avoids hard dependency on a single AI vendor. Switching from Anthropic to OpenAI or Gemini should require only a config change, not code changes in business logic.  
**Trade-off:** Initial overhead of writing the abstraction layer; justified by vendor risk management.
