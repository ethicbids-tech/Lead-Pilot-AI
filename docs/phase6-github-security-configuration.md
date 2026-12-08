# LeadPilot AI — GitHub Security Configuration Review
**Repository:** https://github.com/ethicbids-tech/Lead-Pilot-AI  
**Date:** 2026-12-08

> All settings below require manual configuration in the GitHub repository settings by an account owner/admin (`ethicbids-tech`). No repository settings were modified automatically.

---

## Recommended Repository & Branch Settings

| Category | Recommended Setting | Action Needed |
|---|---|---|
| **Branch Protection (`master`)** | Enable branch protection rule for `master`; require pull request before merging (1 approval); dismiss stale approvals on new commits; disallow force pushes & branch deletion | Manual (GitHub Settings → Branches) |
| **Required CI Checks** | Require `Backend Tests & Migrations` and `Frontend Type-Check, Test, Lint & Build` to pass before merging | Manual (after `requirements.txt` fix is pushed and green) |
| **Dependabot** | Enable Dependabot alerts and security updates for `pip` (`/backend`) and `npm` (`/frontend`) | Manual (GitHub Settings → Code security) |
| **Secret Scanning & Push Protection** | Enable GitHub Secret Scanning and Push Protection to block accidental key commits | Manual (GitHub Settings → Code security) |
| **GitHub Actions Permissions** | Set `GITHUB_TOKEN` default permissions to **Read repository contents** (`contents: read`) | Manual (GitHub Settings → Actions → General) |
| **Third-Party Action Pinning** | Pin `actions/checkout` and `actions/setup-python` / `actions/setup-node` to immutable commit SHAs instead of mutable `@v4`/`@v5` tags before production | Recommended before production |
