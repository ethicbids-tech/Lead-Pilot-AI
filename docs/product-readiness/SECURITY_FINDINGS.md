# LeadPilot AI — Security Findings Register

**Date:** 2026-12-09  
**Alignment:** OWASP ASVS / OWASP Top 10 (Application & Staging Review)

| ID | Severity | Area | Finding & Evidence | Remediation / Status |
| --- | --- | --- | --- | --- |
| **SEC-01** | **High** | `backend/app/api/v1/leads.py` | `import_csv_leads` previously read unbounded uploads into memory and lacked `None`/case-insensitive `.csv` checks. | **FIXED** — Enforced 5 MB limit (`413`), `.csv` validation (`400`), empty check (`400`), and `test_csv_import_validation_and_size_limit`. |
| **SEC-02** | **High** | `backend/app/core/email.py`, `organisations.py`, `organisation_service.py` | Resend retries lacked persisted per-operation `Idempotency-Key` separation between initial send and intentional resend. | **FIXED** — Added persisted `delivery_idempotency_key` (`010_invite_delivery_idempotency_key.py`), `invite-send-<uuid>` / `invite-resend-<uuid>`, and `test_23` / `test_24`. |
| **SEC-03** | **Medium** | `backend/app/main.py` | `CORSMiddleware` wrapped inside `@app.middleware("http")` decorators, omitting CORS headers on `429` rate-limit responses. | **FIXED** — Moved `CORSMiddleware` outermost after `@app.middleware` decorators. |
| **SEC-04** | **High** | `backend/app/api/v1/auth.py`, `dependencies.py`, `frontend/src/lib/auth.ts`, `api.ts` | Previous JS-accessible `js-cookie` + `localStorage` JWT storage created XSS token-theft exposure. | **FIXED** — Migrated to `HttpOnly` `leadpilot_access_token` & `leadpilot_refresh_token` cookies, `X-CSRF-Token` double-submit protection, `jti` refresh rotation & logout revocation (`test_phase10_security_hardening.py`). |
| **SEC-05** | **Medium** | `backend/app/core/rate_limit.py`, `requirements.txt` | In-memory per-process sliding window resets on restart and does not share across multiple workers. | **FIXED** — Implemented Redis-backed (`redis==6.4.0`) distributed sliding-window rate limiter with graceful in-memory fallback (`test_03` / `test_04`). |
| **SEC-06** | **Medium** | `frontend/package-lock.json` | `npm audit --omit=dev` reports `3` advisories (`postcss@8.4.31`, `next@15.5.29`, `zod@3.25.76`), all requiring breaking major upgrades (`next@16.5.1`, `zod@4.6.7`). | **OPEN (Accepted Residual Risk)** — See `DEPENDENCY_AUDIT.md`. |
| **SEC-07** | **Low** | `backend/app/api/v1/auth.py` | Self-serve password reset ("Forgot password") is not implemented (authenticated `POST /users/me/change-password` exists). | **OPEN (Documented)** — Tracked as commercial readiness gap. |
