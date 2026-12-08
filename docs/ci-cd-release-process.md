# LeadPilot AI — CI/CD & Release Process
**Date:** 2026-12-08

---

## 1. Continuous Integration Pipeline

Defined in [ci.yml](file:///e:/ethic%20ai/.github/workflows/ci.yml):
- **Backend Job:** Installs `backend/requirements.txt` on Python 3.14, runs `python -m pytest tests/ -v --tb=short`, verifies `alembic heads`, and executes `python -m app.scripts.verify_system`.
- **Frontend Job:** Runs `npm ci` using `frontend/package-lock.json`, then executes `npm run type-check`, `npm test`, `npm run lint`, and `npm run build`.
- **Secrets Policy:** CI uses ephemeral test placeholders only; no production secrets are stored in workflows or repo files. No automatic production deployment is enabled.

## 2. Release Gate Checklist

1. CI workflow green on target release commit.
2. Staging PostgreSQL `alembic upgrade head` verified at `009`.
3. Staging SMTP test mailbox verified with `EMAIL_PROVIDER=smtp`.
4. Explicit stakeholder approval obtained before production deployment.
