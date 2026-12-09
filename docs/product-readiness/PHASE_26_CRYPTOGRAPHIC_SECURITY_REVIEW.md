# LeadPilot AI — Phase 26 Cryptographic Security Review & Pre-Deployment Gate

**Date:** 2026-12-09  
**Baseline Reviewed:** `e6e13d42640532bc4012d823dead839c819aef5a` (`CI 48307972105`)

## 1. Backend Cryptographic Remediation (`python-jose` & `ecdsa` Eliminated)

### Findings Before Remediation (`pip-audit -r requirements.txt --format json`)
- **`python-jose==3.5.0` — `PYSEC-2026-4298`** (`CVE-2026-85394`, `GHSA-3qf3-8w2g-rqmx`): Fails to validate asymmetric keys in HMAC initialization, accepting DER-encoded public keys lacking PEM armor or SSH prefixes.
- **`ecdsa==0.19.2` — `PYSEC-2026-1325`** (`CVE-2024-23342`, `GHSA-wj6h-64fc-37mp`): Minerva timing attack on P-256 `SigningKey.sign_digest()`. Installed solely as a transitive dependency of `python-jose` (`Required-by: python-jose`; LeadPilot AI never called ECDSA signing APIs).

### Remediation Implemented
1. **Migrated JWT library:** Replaced `python-jose[cryptography]==3.5.0` with **`PyJWT[crypto]==2.15.1`** in [requirements.txt](file:///e:/ethic%20ai/backend/requirements.txt) and [security.py](file:///e:/ethic%20ai/backend/app/core/security.py).
2. **Hardened JWT validation (`_get_validated_jwt_config` & `verify_token`):**
   - Explicitly allowlists `ALLOWED_JWT_ALGORITHMS = frozenset({"HS256"})`.
   - Rejects asymmetric PEM, SSH (`ssh-rsa`, `ssh-ed25519`, `ecdsa-sha2-`), and DER/SPKI key prefixes (`\x30\x82`, `MII`, `MFk`, `MFw`) from HMAC key configuration.
   - Verifies unverified header `alg == algorithm` before `jwt.decode(..., algorithms=[algorithm], options={"require": ["exp", "sub", "type", "jti"]})`.
   - Preserves existing HS256 claim structure (`sub`, `org`, `role`, `type`, `jti`, `exp`), refresh rotation, cookie handling, and CSRF protection with zero breaking session changes.
3. **Adversarial regression suite:** Added 9 tests in [test_jwt_security_phase26.py](file:///e:/ethic%20ai/backend/tests/test_jwt_security_phase26.py) covering `alg: none`, `HS384`/`HS512`/`RS256`/`ES256` header confusion, PEM/DER/SSH public key injection into `SECRET_KEY`, disallowed `settings.ALGORITHM`, expired/tampered/missing-claim tokens, and claim preservation.
4. **Post-remediation `pip-audit -r requirements.txt`:** **`No known vulnerabilities found`** (`PIP_AUDIT_EXIT=0`); `pip check` clean (`PIP_CHECK_EXIT=0`); `131/131` backend tests passed (`PYTEST_EXIT=0`); `verify_system` passed (`VERIFY_EXIT=0`).

## 2. Advisory Classification Matrix

| Advisory / Package | Installed Version | Classification | Evidence / Rationale |
| --- | --- | --- | --- |
| `PYSEC-2026-4298` (`python-jose`) | Removed (`3.5.0` → `PyJWT 2.15.1`) | **Remediated** | `python-jose` uninstalled & replaced by `PyJWT[crypto]==2.15.1` + explicit allowlist & key checks (`9/9` adversarial tests pass; `pip-audit` reports 0 vulns). |
| `PYSEC-2026-1325` (`ecdsa`) | Removed (`0.19.2` uninstalled) | **Remediated** | Transitive dependency of `python-jose` removed completely; `pip-audit` reports 0 vulns. |
| `postcss` (`GHSA-qx2v-qp2m-jg93`, `GHSA-6g55-p6wh-862q`, `GHSA-fxqj-rqcc-2cmp`, `GHSA-r28c-9q8g-f849`) | `8.4.31` (nested in `next@15.5.29`; root `postcss` is `8.5.34`) | **Not exploitable in the verified application path** | Build-time CSS compilation only on trusted repo styles; requires `next@16.5.1` major upgrade (deferred). |
| `next` (`15.5.29` moderate rollup) | `15.5.29` | **Not exploitable in the verified application path** | Rollup of nested build-time `postcss@8.4.31`; `15.5.29` is latest 15.x release (`next@16.5.1` deferred). |
| `zod` (`GHSA-mrhx-c7xc-m3w5` high) | `3.25.76` | **Accepted residual risk** | Client-side form field validation only (scalar strings in browser); backend validates via Pydantic (`zod@4.6.7` major upgrade deferred). |

## 3. Pre-Deployment Security Gate Decision
- **Backend & Cryptographic Gate:** **PASS (`0` `pip-audit` vulnerabilities, `131/131` backend tests pass)**
- **Frontend & Edge Build Gate:** **PASS (`0` critical advisories, `12/12` Vitest tests, `tsc`, `lint`, `next build`, OpenNext Cloudflare build)**
- **Hosted Deployment Status:** **`STAGING BLOCKED — EXTERNAL ACCESS REQUIRED`** (Cloudflare/Supabase/Upstash/Render accounts not authenticated/provisioned locally).
