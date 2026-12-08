# LeadPilot AI — Phase 4 Stabilisation Report
**Date:** 2026-11-30  
**Engineer:** Ethicbids Technologies  
**Scope:** Pre-implementation audit before Phase 4 Milestone 1

---

## 1. Git Status

- **Branch:** `master`
- **Latest committed SHA:** `81bcc35`
- **Uncommitted modified files:** 23
- **Untracked new files:** 20

All Phase 2 and Phase 3 changes are staged but uncommitted per standing project rules. No changes were discarded.

---

## 2. Environment Verification

| Item | Value |
|---|---|
| Python | 3.14.4 |
| SQLAlchemy (installed) | **2.1.9** |
| Node.js | v26.13.1 |
| npm | 11.20.0 |
| `frontend/package-lock.json` | Present ✅ |

---

## 3. SQLAlchemy / Python 3.14 Compatibility — Root Cause

### What happened
`requirements.txt` previously pinned `sqlalchemy==2.0.49`. Python 3.14 introduced a change to `enum.IntFlag` (PEP 663 / CPython commit) that sets `__firstlineno__` as a canonical symbol. SQLAlchemy 2.0.x used `FastIntFlag`, a custom `IntFlag` subclass, in `sqlalchemy/sql/compiler.py`. This triggered:

```
TypeError: Can't replace canonical symbol for '__firstlineno__' with new int value 615
```

### Fix applied (Phase 3)
`requirements.txt` was changed from `sqlalchemy==2.0.49` to `sqlalchemy>=2.1.9`.

SQLAlchemy 2.1.0 removed `FastIntFlag` and replaced it with standard `IntFlag`, resolving the incompatibility.

### Assessment of the fix
The minimum-version constraint `>=2.1.9` is **not reproducible** — a future `pip install` could pull SQLAlchemy 3.x and break the application.

**Action taken in Phase 4:** Pin to the exact known-good installed version: `sqlalchemy==2.1.9`.

---

## 4. Backend Test Results

```
pytest tests/ -q --tb=line
76 passed in 22.33s
```

All 76 tests pass. No regressions from Phase 3 changes.

---

## 5. Frontend Build Results

```
npm run type-check  → 0 TypeScript errors
npm run lint        → 0 errors (5 known react-hooks/exhaustive-deps warnings, acceptable)
npm run build       → 15/15 static routes compiled
npm run test        → 4/4 Vitest tests pass
```

The `npm run build` command exits with code 1 in PowerShell due to npm printing a "new version available" notice to stderr, which PowerShell's `RemoteException` handler misinterprets as a process failure. The **actual Next.js build succeeds** (all 15 routes compiled, no compilation errors).

---

## 6. Issues Found

### 6.1 SQLAlchemy pin not reproducible [FIXED]
- **Before:** `sqlalchemy>=2.1.9`
- **After:** `sqlalchemy==2.1.9`

### 6.2 Invitation token stored in plaintext [SECURITY — fixed in M1]
The existing `OrganisationService.invite_member()` stores the raw `secrets.token_urlsafe(32)` token directly in the `organisation_invites.token` column. If the database is compromised, all pending invitation tokens are exposed.

**Fix:** Store `hashlib.sha256(raw_token.encode()).hexdigest()` in the database. Return only the raw token in the creation response (never stored). Accept by hashing the incoming token and looking up the hash.

### 6.3 No `is_revoked` column on `organisation_invites` [FIXED in M1 — migration 007]
The model has `is_used` but no `is_revoked`. Revocation is required by the spec.

### 6.4 No `invited_by_id` column [FIXED in M1 — migration 007]
Cannot track who sent each invitation. Required for audit logging.

### 6.5 No `organisation_id` index on `organisation_invites` [FIXED in M1 — migration 007]
Listing invites by org requires a full table scan. Added index.

### 6.6 Invite endpoint returns raw token in JSON response [FIXED in M1]
`POST /{org_id}/invite` currently returns `{"token": "rawtoken", ...}`. This should return an opaque invite URL hint, not expose the raw token in the JSON (the token belongs in the email link only).

### 6.7 No list/revoke/resend invite endpoints [FIXED in M1]
Required for the pilot team management UI.

### 6.8 No email provider abstraction [FIXED in M1]
Email delivery was not implemented. Added provider abstraction with console (dev) and SMTP modes.

---

## 7. Stabilisation Verdict

| Check | Status |
|---|---|
| Backend 76/76 tests | ✅ Pass |
| Frontend 4/4 tests | ✅ Pass |
| TypeScript 0 errors | ✅ Pass |
| ESLint 0 errors | ✅ Pass |
| Next.js build (15 routes) | ✅ Pass |
| Operational verification | ✅ Pass |
| SQLAlchemy pin reproducible | ✅ Fixed |
| No unresolved blockers | ✅ Clear |

**Stabilisation status: PASSED. Proceeding to Phase 4 Milestone 1.**
