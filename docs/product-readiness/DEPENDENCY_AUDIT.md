# LeadPilot AI — Dependency & Supply Chain Audit

**Date:** 2026-12-09

## 1. Frontend Production Audit (`npm audit --omit=dev`, `AUDIT_EXIT=1`)
`3` vulnerabilities (`0` critical, `2` high, `1` moderate) across production dependencies:

| Package | Installed | Dependency Path | Advisories (GHSA / CWE / Severity) | Vulnerable Range | Fix Available | Reachability & Disposition |
| --- | --- | --- | --- | --- | --- | --- |
| `postcss` | `8.4.31` | `next@15.5.29 > postcss@8.4.31` | **GHSA-qx2v-qp2m-jg93** (Mod), **GHSA-6g55-p6wh-862q** (High), **GHSA-fxqj-rqcc-2cmp** (Mod), **GHSA-r28c-9q8g-f849** (High) | `<=8.5.22` | `next@16.5.1` (`isSemVerMajor: true`) | Build-time CSS compilation only; not reachable from untrusted user CSS in production. No non-major fix exists. |
| `next` | `15.5.29` | Direct `next@15.5.29` | Transitive solely via `postcss` above | `9.3.4-canary.0 - 16.3.0-preview.10` | `next@16.5.1` (`isSemVerMajor: true`) | Next.js 15.5.29 retained; major upgrade to v16 deferred for explicit compatibility testing. |
| `zod` | `3.25.76` | Direct `zod@^3.23.8` | **GHSA-mrhx-c7xc-m3w5** (CWE-770, High) | `<4.6.6` | `zod@4.6.7` (`isSemVerMajor: true`) | Client-side form validation (`@hookform/resolvers@^3.9.1` targets Zod v3). Major v4 upgrade deferred. |

## 2. Backend Dependency Check
- `python -m pip check`: `No broken requirements found.` (`PIP_CHECK_EXIT=0`).
- `pip-audit`: Not installed in local Python environment.
