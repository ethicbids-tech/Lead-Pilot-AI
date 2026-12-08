# LeadPilot AI — Final Security Audit (OWASP-Oriented)
**Date:** 2026-12-08  
**Disclaimer:** This is an internal engineering security review and automated regression audit. A third-party professional penetration test has **not** been performed.

---

## Findings & Verification Table

| # | Severity | Component | Evidence / Risk | Remediation | Verification |
|---|---|---|---|---|---|
| 1 | **High** | `dependencies.py`, `auth.py`, `auth_service.py` | Deactivated users/members kept JWT access until expiry | Check `User.is_active` & `Membership.is_active` on every request & refresh; sync `role` from DB | **PASS** (`test_member_deactivation_and_user_deactivation_revoke_jwt_immediately`) |
| 2 | **High** | `organisations.py`, `organisation_service.py` | Plaintext invite token storage risk | Store `SHA-256` hash only; single-use, expiry, revocation, token rotation | **PASS** (`test_invitations.py` 19/19) |
| 3 | **Medium** | `main.py` (`GET /ready`) | Imported wrong session symbol & leaked `str(e)` on 503 | Fixed to `AsyncSessionLocal` / `get_db` override & removed `detail` leak | **PASS** (`test_health_and_readiness_probes`) |
| 4 | **Medium** | `main.py` (OWASP Headers) | Missing `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy` | Added `security_headers_middleware` | **PASS** (`test_health_and_readiness_probes`) |
| 5 | **Medium** | `organisations.py` (`/export`) | CSV formula injection risk (`=`, `+`, `-`, `@`) | Added `_sanitize_csv_cell` prefixing `'` | **PASS** (`test_settings_persistence_and_csv_formula_sanitization`) |
| 6 | **High/Crit** | `frontend/package-lock.json` | `npm audit` reports `12` advisories (`1` low, `3` moderate, `4` high, `4` critical, incl. `zod <4.6.6`, `tinypool`) requiring `--force` breaking upgrades | Documented; avoided breaking major bumps without regression suite | **OPEN** (requires controlled dependency upgrade window) |
| 7 | **Info** | `001_initial_schema.py` | PostgreSQL RLS uses permissive `USING (true)` on 2 tables; tenant isolation is enforced in app layer | Documented accurately in DB report | **PASS** (app-layer IDOR tests pass) |
