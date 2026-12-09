# LeadPilot AI — Remaining Blockers Register

**Date:** 2026-12-09

| # | Blocker | Category | Impact | Exact Unblock Action |
| --- | --- | --- | --- | --- |
| 1 | **Backend Docker Image Build Blocked by VM PyPI Network Timeout** | Infrastructure | `docker compose config -q` (`0`) and PostgreSQL `16.16` container/migrations/tests **PASS**, but `docker build -t leadpilot-backend ./backend` failed (`exit 1`) due to `ReadTimeoutError` / `[Errno 101] Network is unreachable` to `pypi.org` / `files.pythonhosted.org` inside the Docker Desktop VM | Build the image in Render/GitHub Actions CI or resolve Docker Desktop VM outbound HTTPS/IPv6 routing and re-run `docker build -t leadpilot-backend ./backend`. |
| 2 | **Unprovisioned Cloud Providers** | Staging | Live Render, Supabase, Vercel, and Resend delivery/health unverified | Provision accounts/keys, verify Resend DNS (`SPF`/`DKIM`), enter Render `sync: false` secrets, and run `docs/staging/staging-validation-plan.md`. |
| 3 | **Vercel Pro Commercial Plan** | Licensing | Vercel Hobby prohibits commercial SaaS deployments | Obtain budget approval and upgrade Vercel project to **Vercel Pro**. |
| 4 | **3 Production npm Advisories** | Dependencies | `postcss@8.4.31`, `next@15.5.29`, `zod@3.25.76` flagged by `npm audit --omit=dev` | Plan controlled major upgrade to `next@16.x` and `zod@4.x` with full regression testing. |
| 5 | **Commercial & Security Hardening Gaps** | Product / Security | Missing payment gateway, password reset flow, `HttpOnly` cookie auth, Redis rate limiting, and DPDP legal review | Implement before commercial launch. |
