# LeadPilot AI — Phase 13 Dependency Security Gate

**Date:** 2026-12-09  
**Baseline Commit:** `7cac22cf3b31e843eaf5bd2c6caff2d4b65207fd`  
**Audit Command:** `npm audit --omit=dev --json` (in `frontend/`)  
**Totals:** `3` advisories (`0` critical, `2` high, `1` moderate, `0` low)

## 1. Production Advisory Breakdown

| Package | Installed Version | Vulnerable Range | Dependency Path | Advisory IDs & Severity | Reachability & Exploitability in LeadPilot AI | Available Patch & Decision |
| --- | --- | --- | --- | --- | --- | --- |
| `postcss` | `8.4.31` (nested in `next`) | `<=8.5.22` | `next@15.5.29` → `postcss@8.4.31` (root `postcss` is `8.5.34`) | `GHSA-qx2v-qp2m-jg93` (moderate), `GHSA-6g55-p6wh-862q` (high), `GHSA-fxqj-rqcc-2cmp` (moderate), `GHSA-r28c-9q8g-f849` (high) | **Not reachable in production runtime.** Used only at build time by Next.js on trusted repository stylesheets (`globals.css`/Tailwind); no untrusted CSS or `sourceMappingURL` is parsed at runtime. | Patched only via `next@16.5.1` (**major upgrade**). **Deferred** per Phase 13 policy (no blind major framework upgrades). |
| `next` | `15.5.29` | `9.3.4-canary.0 - 16.3.0-preview.10` | Direct (`next@15.5.29`) | Moderate (rollup of nested `postcss@8.4.31` advisories) | **Not reachable in production runtime** (build-time CSS pipeline only). | `next@16.5.1` (**major upgrade**). **Deferred**; `15.5.29` is the latest patched 15.x release. |
| `zod` | `3.25.76` | `<4.6.6` | Direct (`zod@3.25.76`) | `GHSA-mrhx-c7xc-m3w5` (high) — memory exhaustion validating oversized constrained collections | **Low / Not server-exploitable.** Used strictly client-side with `react-hook-form` + `@hookform/resolvers@^3.9.1` on scalar form fields (email, password, name, phone). Backend API validation uses Python `Pydantic`, not `zod`. | `zod@4.6.7` (**major upgrade** requiring `@hookform/resolvers` v4/v5 migration). **Deferred**. |

## 2. Gate Decision
- **Critical exploitable vulnerabilities:** `0`
- **Gate Result:** **PASS FOR STAGING DEPLOYMENT** (no critical or server-reachable high advisories remain; major framework upgrades `next@16.x` and `zod@4.x` remain tracked in `REMAINING_BLOCKERS.md`).
