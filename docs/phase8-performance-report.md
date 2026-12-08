# LeadPilot AI — Phase 8 Performance Report
**Date:** 2026-12-08  
**Environment:** Local Windows 11 / Python 3.14.4 / SQLite in-memory (`aiosqlite`) & Next.js 15.1.0 production build

---

## Measured Local Execution Timings (Actual Observed)

| Measurement | Observed Result | Notes |
|---|---|---|
| `GET /health` (ASGI in-process) | `9.65 ms` (HTTP 200) | Measured after Phase 7 `/ready` fix |
| Full Backend Suite (108 tests incl. 23-step E2E & CSV import) | `38.36 s` (107 tests) / `3.50 s` (8 security tests) | Includes DB setup/teardown per test |
| Frontend Unit Tests (`vitest run`) | `612 ms` (4 tests) | Next.js build verified (`17` routes) |
| Live Staging PostgreSQL / Network Latency | **NOT TESTED** | Pending staging deployment |

> No production performance claims or invented latency numbers are included. Staging load & dashboard timing benchmarks will be collected once staging infrastructure is provisioned.
