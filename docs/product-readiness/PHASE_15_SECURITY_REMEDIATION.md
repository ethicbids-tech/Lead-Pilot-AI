# LeadPilot AI — Phase 15 Dependency & Security Remediation

**Date:** 2026-12-09

## 1. Backend Dependency Audit (`pip-audit -r requirements.txt`)
Initial scan found **14 known vulnerabilities in 6 packages**. Applied compatible non-breaking upgrades in [requirements.txt](file:///e:/ethic%20ai/backend/requirements.txt):

| Package | Before | After (Patched) | Resolved Advisories |
| --- | --- | --- | --- |
| `pydantic-settings` | `2.14.0` | `2.14.2` | `CVE-2026-58203` |
| `python-multipart` | `0.0.27` | `0.0.31` | `PYSEC-2026-3040`, `PYSEC-2026-3036`, `PYSEC-2026-3037` |
| `python-dotenv` | `1.0.1` | `1.2.2` | `PYSEC-2026-2270` |
| `anyio` | `4.13.0` | `4.14.2` | `PYSEC-2026-4025`, `PYSEC-2026-4024` |

### Remaining Backend Advisories (`3` in `2` packages — No Upstream Fix)
- `python-jose==3.5.0` (`PYSEC-2026-4298`) & transitive `ecdsa==0.19.2` (`PYSEC-2026-1325` x2): No upstream patched version exists in `pip-audit`. LeadPilot AI uses `ALGORITHM=HS256` (symmetric HMAC-SHA256) rather than ECDSA JWT signing; migrating to `PyJWT` is tracked as a future hardening improvement.
- **Post-patch verification:** `pip check` passed (`PIP_CHECK_EXIT=0`), `pytest tests/` passed (**122/122**), `verify_system` passed (`VERIFY_EXIT=0`).

## 2. Frontend Production Advisories (`npm audit --omit=dev`)
`3` advisories (`0` critical, `2` high, `1` moderate) — unchanged:
- `postcss@8.4.31` (nested inside `next@15.5.29`, build-time CSS only; `next@16.5.1` major upgrade deferred)
- `next@15.5.29` (moderate rollup of nested `postcss`; `next@16.5.1` major upgrade deferred)
- `zod@3.25.76` (`GHSA-mrhx-c7xc-m3w5` high, client-side form validation only; backend validates via Pydantic; `zod@4.6.7` major upgrade deferred).
