"""CI runtime acceptance suite against a live LeadPilot AI container + PostgreSQL 16.

Uses only the Python standard library so it can execute cleanly on any CI runner
against the containerized FastAPI server (default: http://127.0.0.1:8000).
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
import uuid

BASE_URL = os.environ.get("ACCEPTANCE_BASE_URL", "http://127.0.0.1:8000").rstrip("/")


def request(
    method: str,
    path: str,
    *,
    token: str | None = None,
    json_body: dict | None = None,
    raw_body: bytes | None = None,
    content_type: str | None = None,
) -> tuple[int, dict | str]:
    url = f"{BASE_URL}{path}"
    headers: dict[str, str] = {}
    data: bytes | None = None

    if token:
        headers["Authorization"] = f"Bearer {token}"
    if json_body is not None:
        data = json.dumps(json_body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    elif raw_body is not None:
        data = raw_body
        if content_type:
            headers["Content-Type"] = content_type

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            ctype = resp.headers.get("Content-Type", "")
            if "application/json" in ctype:
                return resp.status, json.loads(body)
            return resp.status, body
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            return exc.code, json.loads(body)
        except json.JSONDecodeError:
            return exc.code, body


def assert_status(actual: int, expected: int, label: str, payload: object = None) -> None:
    if actual != expected:
        raise AssertionError(f"{label}: expected HTTP {expected}, got {actual} ({payload})")


def run_acceptance() -> None:
    run_id = uuid.uuid4().hex[:8]
    passed = 0

    # 1. Health & Readiness
    code, health = request("GET", "/health")
    assert_status(code, 200, "GET /health", health)
    assert isinstance(health, dict) and health.get("status") == "ok", health
    passed += 1

    code, ready = request("GET", "/ready")
    assert_status(code, 200, "GET /ready", ready)
    assert isinstance(ready, dict) and ready.get("database") == "connected", ready
    passed += 1

    # 2. Register Organisation A & B
    org_a_email = f"admin-a-{run_id}@example.edu"
    org_b_email = f"admin-b-{run_id}@example.edu"
    pw = "StrongPass@123"

    code, reg_a = request(
        "POST",
        "/api/v1/auth/register",
        json_body={
            "email": org_a_email,
            "password": pw,
            "full_name": "CI Admin A",
            "organisation_name": f"CI Institute A {run_id}",
        },
    )
    assert_status(code, 201, "Register Org A", reg_a)
    token_a = reg_a["access_token"]
    code, orgs_a = request("GET", "/api/v1/organisations", token=token_a)
    assert_status(code, 200, "List Org A", orgs_a)
    org_a_id = orgs_a[0]["id"]
    passed += 1

    code, reg_b = request(
        "POST",
        "/api/v1/auth/register",
        json_body={
            "email": org_b_email,
            "password": pw,
            "full_name": "CI Admin B",
            "organisation_name": f"CI Institute B {run_id}",
        },
    )
    assert_status(code, 201, "Register Org B", reg_b)
    token_b = reg_b["access_token"]
    passed += 1

    # 3. Invite, Resend, Accept & RBAC / Cross-Org Admin Isolation check
    counsellor_email = f"counsellor-{run_id}@example.edu"
    code, inv = request(
        "POST",
        f"/api/v1/organisations/{org_a_id}/invites",
        token=token_a,
        json_body={"email": counsellor_email, "role": "counsellor"},
    )
    assert_status(code, 201, "Invite counsellor", inv)
    invite_id = inv["id"]

    code, resent = request(
        "POST",
        f"/api/v1/organisations/{org_a_id}/invites/{invite_id}/resend",
        token=token_a,
    )
    assert_status(code, 200, "Resend invite", resent)
    invite_token = resent["accept_url"].split("token=")[1]

    # Register counsellor user, then accept invite to Org A
    code, reg_c = request(
        "POST",
        "/api/v1/auth/register",
        json_body={
            "email": counsellor_email,
            "password": pw,
            "full_name": "CI Counsellor",
            "organisation_name": f"Counsellor Temp Org {run_id}",
        },
    )
    assert_status(code, 201, "Register Counsellor User", reg_c)
    token_c = reg_c["access_token"]

    code, accepted = request(
        "POST",
        "/api/v1/organisations/invites/accept",
        token=token_c,
        json_body={"token": invite_token},
    )
    assert_status(code, 200, "Accept invite", accepted)
    assert accepted.get("role") == "counsellor", accepted
    assert accepted.get("organisation_id") == org_a_id, accepted

    # Non-member / external org user must be forbidden (403) from Org A invites
    code, forbidden_inv = request(
        "POST",
        f"/api/v1/organisations/{org_a_id}/invites",
        token=token_b,
        json_body={"email": f"blocked-{run_id}@example.edu", "role": "counsellor"},
    )
    assert_status(code, 403, "Cross-org invite block", forbidden_inv)
    passed += 1

    # 4. Lead CRUD, Cross-Tenant Isolation & CSV Export
    code, lead = request(
        "POST",
        "/api/v1/leads",
        token=token_a,
        json_body={
            "first_name": "=CMD|'/C calc'!A0",
            "last_name": "Synthetic",
            "phone": "9876543210",
            "email": f"student-{run_id}@example.edu",
            "course_of_interest": "B.Tech AI",
            "source": "website",
        },
    )
    assert_status(code, 201, "Create lead", lead)
    lead_id = lead["id"]

    # Org B must NOT access Org A lead
    code, cross_tenant = request("GET", f"/api/v1/leads/{lead_id}", token=token_b)
    if code not in (403, 404):
        raise AssertionError(f"Cross-tenant isolation failed: got HTTP {code}")
    passed += 1

    # CSV Export formula sanitization check
    code, csv_text = request("GET", f"/api/v1/organisations/{org_a_id}/export?format=csv", token=token_a)
    assert_status(code, 200, "Export leads CSV", csv_text)
    if not isinstance(csv_text, str) or "'=CMD|" not in csv_text:
        raise AssertionError("CSV formula sanitization prefix missing in export")
    passed += 1

    # 5. Follow-up, Recovery, AI Human Approval & Executive Report
    code, fu = request(
        "POST",
        "/api/v1/followups",
        token=token_a,
        json_body={
            "lead_id": lead_id,
            "title": "CI follow-up verification",
            "scheduled_at": "2026-12-10T10:00:00Z",
        },
    )
    assert_status(code, 201, "Create follow-up", fu)

    code, rec = request("POST", f"/api/v1/recovery/scores/{lead_id}/recalculate", token=token_a)
    assert_status(code, 200, "Recalculate recovery", rec)

    code, ai_gen = request(
        "POST",
        "/api/v1/ai/generate",
        token=token_a,
        json_body={
            "lead_id": lead_id,
            "language": "bilingual",
            "objective": "followup",
            "channel": "whatsapp",
        },
    )
    assert_status(code, 201, "Generate AI message", ai_gen)
    gen_id = ai_gen["id"]

    code, approved = request(
        "POST",
        f"/api/v1/ai/messages/{gen_id}/approve",
        token=token_a,
    )
    assert_status(code, 200, "Approve AI message", approved)

    code, exec_report = request("GET", "/api/v1/reports/executive", token=token_a)
    assert_status(code, 200, "Executive report", exec_report)
    passed += 1

    print(f"CI_PG_RUNTIME_ACCEPTANCE_PASS: {passed}/8 checks passed")


if __name__ == "__main__":
    try:
        run_acceptance()
    except Exception as exc:
        print(f"CI_PG_RUNTIME_ACCEPTANCE_FAIL: {exc}", file=sys.stderr)
        sys.exit(1)
