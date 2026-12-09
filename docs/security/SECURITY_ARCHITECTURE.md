# LeadPilot AI — Security Architecture

## 1. Implemented Controls
- **Password Hashing:** `bcrypt` via `passlib` (`backend/app/core/security.py`).
- **Authentication & Authorization:** HS256 JWT (access + refresh tokens) with active user & active organisation membership verification and 5-role RBAC (`super_admin`, `owner`, `admission_manager`, `counsellor`, `auditor`, `viewer` where supported).
- **Tenant Isolation:** Organisation-scoped queries and server-side ownership checks enforced across all domain services and verified with cross-tenant API and browser tests.
- **Upload & Export Safety:** `5 MB` CSV upload cap (`413`), `.csv` extension check (`400`), and formula-injection prefix neutralization (`'` prefix on `=`, `+`, `-`, `@`) in exports.
- **Email & AI Guardrails:** Persisted per-operation `Idempotency-Key` (`invite-send-<uuid>` / `invite-resend-<uuid>`, never exposed in `InviteResponse` or logs), mandatory human approval before AI message sending, and student opt-out enforcement.
- **Container & CI Security:** Non-root `appuser` (`uid=1001`) in `backend/Dockerfile`, `.dockerignore` excluding `.env*`/keys/DBs, and automated multi-layer `docker save` secret scanning (`scripts/ci_docker_layer_scan.py`, `8/8` unit tests).

## 2. Open Tracked Items (Pre-Commercial Launch)
- `SEC-04`: Frontend stores JWTs in JS-accessible `js-cookie` + `localStorage` (not `HttpOnly`).
- `SEC-05`: Rate limiter is in-memory per-process; migrate to Redis for multi-worker production.
- `SEC-06`: `3` production npm advisories (`postcss`, `next@15.5.29`, `zod@3.25.76`) requiring breaking major upgrades (`next@16.5.1`, `zod@4.6.7`).
- `SEC-07`: Self-serve password reset email flow not yet implemented.
