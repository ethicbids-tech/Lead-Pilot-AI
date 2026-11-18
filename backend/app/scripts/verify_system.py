from __future__ import annotations

import asyncio
import sys
import uuid
from datetime import datetime, timedelta, timezone

from app.core.ai.factory import get_llm_provider
from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
    verify_token,
)
from app.models.activity import Activity
from app.models.lead import Lead
from app.services.lead_scoring_service import LeadScoringService


def check_security():
    print("🔒 1. Verifying Security & Token Subsystem...")
    plain = "SuperSecretPassword123!"
    hashed = hash_password(plain)
    assert verify_password(plain, hashed), "Password verification failed"
    assert not verify_password("WrongPassword!", hashed), "Password mismatch check failed"

    user_id = str(uuid.uuid4())
    org_id = str(uuid.uuid4())
    token = create_access_token(user_id=user_id, organisation_id=org_id, role="owner")
    claims = verify_token(token)
    assert claims["sub"] == user_id, "User ID claim mismatch"
    assert claims["org"] == org_id, "Organisation ID claim mismatch"
    assert claims["role"] == "owner", "Role claim mismatch"
    print("   ✅ Password hashing and JWT claims verified.")


def check_scoring_engine():
    print("🧠 2. Verifying Explainable Lead Scoring Engine...")
    lead = Lead(
        id=uuid.uuid4(),
        organisation_id=uuid.uuid4(),
        first_name="Priya",
        last_name="Raman",
        email="priya@example.com",
        phone="9840123456",
        course_of_interest="NEET MBBS Intensive",
        status="Counselling Completed",
        score=50,
        priority="Warm",
        created_at=datetime.now(timezone.utc),
    )
    activities = [
        Activity(
            id=uuid.uuid4(),
            organisation_id=lead.organisation_id,
            lead_id=lead.id,
            activity_type="call_completed",
            title="Counseling call answered",
        )
    ]
    explanation = LeadScoringService.calculate_score(lead, activities)
    assert explanation.score >= 75, f"Expected Hot lead (>=75), got {explanation.score}"
    assert explanation.priority == "Hot", f"Expected 'Hot', got {explanation.priority}"
    assert any("High-Intent" in f.name for f in explanation.factors), "Missing High-Intent factor"
    print(f"   ✅ Lead scoring engine verified. Sample score: {explanation.score}/100 ({explanation.priority})")


async def check_ai_provider():
    print("🤖 3. Verifying Bilingual AI Provider Adapter...")
    provider = get_llm_provider()
    res_en = await provider.generate(
        prompt="Candidate: Arun, Course: JEE Advanced, Stage: Contacted, Language: en",
        system_prompt="You are LeadPilot AI educational counseling assistant.",
    )
    assert len(res_en.content) > 0, "Empty content from provider"
    assert "STOP" in res_en.content, "English copy missing opt-out compliance"

    res_ta = await provider.generate(
        prompt="Candidate: Arun, Course: JEE Advanced, Stage: Contacted, Language: ta",
        system_prompt="You are LeadPilot AI educational counseling assistant.",
    )
    assert len(res_ta.content) > 0, "Empty content from provider"
    assert "STOP" in res_ta.content, "Tamil copy missing opt-out compliance"
    assert "வணக்கம்" in res_ta.content, "Tamil copy missing Tamil greeting"
    print("   ✅ Bilingual English & Tamil AI copy generation verified.")


def main():
    print("=" * 70)
    print("🚀 LeadPilot AI — System Self-Check & Operational Verification")
    print("=" * 70)
    print(f"Environment: {settings.ENVIRONMENT}")
    print(f"App Version: {settings.APP_VERSION}")
    print(f"App Name:    {settings.APP_NAME}")
    print("-" * 70)

    try:
        check_security()
        check_scoring_engine()
        asyncio.run(check_ai_provider())
        print("-" * 70)
        print("🎉 All operational self-checks passed successfully!")
        print("=" * 70)
    except Exception as e:
        print(f"❌ Verification failed: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
