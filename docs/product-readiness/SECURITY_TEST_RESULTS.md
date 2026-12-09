# LeadPilot AI — Phase 10 Security & Regression Test Results

**Date:** 2026-12-09

| Suite / Command | Result | Scope & Evidence |
| --- | --- | --- |
| `pytest tests/test_phase10_security_hardening.py -v` | **PASS (`4/4`)** | `HttpOnly` cookies + `X-CSRF-Token` `403`/`201`, refresh rotation + replay `401` + logout revocation `401`, multi-instance Redis rate limiting (`429`), Redis-down in-memory fallback (`429`). (`PHASE10_SEC_EXIT=0`) |
| `pytest tests/ -q --tb=short` | **PASS (`118/118`)** | Full backend suite including auth, RBAC, multi-tenant isolation, invitations (`24/24`), leads/CSV, recovery, AI approval, reporting, and Phase 10 security. (`PYTEST_EXIT=0`) |
| `python -m alembic heads` | **PASS** | `010 (head)` |
| `python -m app.scripts.verify_system` | **PASS** | Security/JWT, scoring, bilingual AI checks (`exit 0`) |
| `python -m pip check` | **PASS** | `No broken requirements found.` (`exit 0`) |
| `python scripts/test_ci_docker_layer_scan.py` | **PASS (`8/8`)** | All-layer Docker image secret scanner (`SCANNER_EXIT=0`) |
| `npm run type-check` | **PASS** | `tsc --noEmit` (`TSC_EXIT=0`) |
| `npm test` | **PASS (`4/4`)** | Vitest unit tests (`VITEST_EXIT=0`) |
| `npm run lint` | **PASS** | `0` errors, `6` pre-existing `react-hooks/exhaustive-deps` warnings (`LINT_EXIT=0`) |
| `npm run build` | **PASS** | Next.js `15.5.29` production build, `15` routes (`BUILD_EXIT=0`) |
| `npm audit --omit=dev` | **WARN (`exit 1`)** | `3` advisories (`postcss`, `next@15.5.29`, `zod@3.25.76` requiring breaking major upgrades) |
