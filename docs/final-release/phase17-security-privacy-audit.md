# Phase 17 — Security & Privacy Release Audit (OWASP & DPDP)
**Date:** 2026-12-08  
**Disclaimer:** Technical security & privacy controls have been audited internally. **Legal compliance is NOT claimed**; qualified Indian legal counsel must review and approve all DPDP Act 2023 and contractual documents prior to customer onboarding.

---

## 1. OWASP Controls Verified
- **Access Control & Session Revocation:** Active `User.is_active` and `Membership.is_active` checked on every request & refresh (`dependencies.py`, `auth.py`, `auth_service.py`); last-owner guard; manager privilege-escalation block; counsellor assigned-lead scoping; cross-tenant IDOR prevention.
- **Cryptography & Tokens:** `bcrypt` password hashing (`security.py` — note: baseline uses `bcrypt` directly rather than `Argon2`); HS256 JWT; `SHA-256` hashed invite tokens with expiry, single-use, revocation, and rotation.
- **Injection & Headers:** Parameterized SQLAlchemy ORM; AI prompt-injection sanitization; CSV formula-injection neutralization (`'=` prefix); OWASP HTTP headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`); `/docs` & `/redoc` disabled in production.
- **Open Dependency Advisory:** After safe `npm audit fix` + `next@15.5.29`, `npm audit --omit=dev` has **0 critical** and 3 remaining (`postcss` via Next 15, `zod <4.6.6`, `next` via `postcss`) requiring breaking major upgrades (`next@16`, `zod@4`); dev-only `vitest`/`tinypool`/`vite`/`esbuild` require `vitest@5`. Scheduled for a controlled upgrade window.

## 2. India DPDP Act 2023 Readiness Checklist (For Legal Counsel Review)
- **Roles:** Educational institution acts as **Data Fiduciary**; Ethicbids Technologies acts as **Data Processor** (DPA required).
- **Consent & Notice:** Student opt-out (`is_opted_out=True`) blocks all AI generation & recovery outreach; human-in-the-loop approval prevents autonomous messaging.
- **Retention, Export & Deletion:** Configurable `retention_days`, tenant-scoped CSV/JSON export, member removal, and user deactivation supported technically; formal grievance officer contact & deletion SLA require legal sign-off.
