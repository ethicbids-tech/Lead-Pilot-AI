# LeadPilot AI — Phase 7 Backup & Restore Report
**Date:** 2026-12-08  
**Classification:** **BLOCKED** (Requires live PostgreSQL 16 staging instance)

---

## 1. Planned Backup Policy

| Parameter | Target |
|---|---|
| **Frequency** | Daily automated `pg_dump` (`--format=custom`) + pre-migration manual snapshot |
| **Retention** | 7 daily + 4 weekly backups |
| **Encryption** | Server-side encrypted storage (AES-256 / cloud provider KMS) |
| **Access Restrictions** | Restricted to infrastructure/release owner; read-only restore role for verification |
| **RPO / RTO** | RPO ≤ 24 hours; RTO ≤ 1 hour |

## 2. Validation Status
- Backup (`pg_dump`) and restoration (`pg_restore` into a separate verification DB + `alembic current` + connectivity check) have **not yet been executed** because no live PostgreSQL instance is provisioned locally.
- Commands are ready in [phase6-postgresql-staging-guide.md](file:///e:/ethic%20ai/docs/phase6-postgresql-staging-guide.md).
