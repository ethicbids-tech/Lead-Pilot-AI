# LeadPilot AI — Security Findings Register

**Date:** 2026-12-09  
**Alignment:** OWASP ASVS / OWASP Top 10 (Application & Staging Review)

| ID | Severity | Area | Finding & Evidence | Remediation / Status |
| --- | --- | --- | --- | --- |
| **SEC-01** | **High** | `backend/app/api/v1/leads.py` | `import_csv_leads` previously read unbounded uploads into memory and lacked `None`/case-insensitive `.csv` checks. | **FIXED** — Enforced 5 MB limit (`413`), `.csv` validation (`400`), empty check (`400`), and `test_csv_import_validation_and_size_limit`. |
| **SEC-02** | **High** | `backend/app/core/email.py`, `organisations.py`, `organisation_service.py` | Resend retries lacked persisted per-operation `Idempotency-Key` separation between initial send and intentional resend. | **FIXED** — Added persisted `delivery_idempotency_key` (`010_invite_delivery_idempotency_key.py`), `invite-send-<uuid>` / `invite-resend-<uuid>`, and `test_23` / `test_24`. |
| **SEC-03** | **Medium** | `backend/app/main.py` | `CORSMiddleware` wrapped inside `@app.middleware("http")` decorators, omitting CORS headers on `429` rate-limit responses. | **FIXED** — Moved `CORSMiddleware` outermost after `@app.middleware` decorators. |
| **SEC-04** | **Medium** | `frontend/src/lib/auth.ts`, `api.ts` | JWT access/refresh tokens are stored in JS-accessible `js-cookie` (`secure: isHttps`, `sameSite: 'lax'`) and `localStorage` (**NOT `HttpOnly`**). Bearer header mitigates ambient-cookie CSRF, but XSS token-read exposure remains. | **OPEN (Documented)** — Full `HttpOnly` cookie migration requires backend cookie-auth redesign; deferred before commercial launch. |
| **SEC-05** | **Medium** | `backend/app/core/rate_limit.py` | In-memory per-process sliding window (`10 req / 60s`). Resets on restart and does not share state across multiple workers. | **OPEN (Documented)** — Safe for single-worker staging (`WEB_CONCURRENCY=1`); migrate to Redis for multi-worker production. |
| **SEC-06** | **Medium** | `frontend/package-lock.json` | `npm audit --omit=dev` reports `3` advisories (`postcss@8.4.31`, `next@15.5.29`, `zod@3.25.76`), all requiring breaking major upgrades (`next@16.5.1`, `zod@4.6.7`). | **OPEN (Accepted Residual Risk)** — See `DEPENDENCY_AUDIT.md`. |
| **SEC-07** | **Low** | `backend/app/api/v1/auth.py` | Self-serve password reset ("Forgot password") is not implemented (authenticated `POST /users/me/change-password` exists). | **OPEN (Documented)** — Tracked as commercial readiness gap. |
