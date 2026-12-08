# LeadPilot AI — Phase 10 Production Security Checklist
**Date:** 2026-12-08

- [x] `ENVIRONMENT=production` disables `/docs`, `/redoc`, `/openapi.json`
- [x] Startup warning checks `SECRET_KEY` and wildcard `CORS_ORIGINS`
- [x] Active `User.is_active` & `Membership.is_active` checked on every authenticated request & token refresh
- [x] `SHA-256` hashed invite tokens, rate limiting, CSV formula sanitization, AI prompt sanitization, opt-out block
- [ ] Provision production 64-char `SECRET_KEY`, strict HTTPS `CORS_ORIGINS`, TLS certificates, and DB SSL (`?ssl=require`)
- [ ] Enable GitHub branch protection, Dependabot, Secret Scanning, and Push Protection
