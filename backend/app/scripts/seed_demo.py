"""
LeadPilot AI — Demo Seed Script
================================
Populates the database with realistic demo data for a pilot institution
(Apex Institute of Technology).

SAFETY RULES:
  • Refuses to run if ENVIRONMENT=production.
  • Idempotent: running it twice will not create duplicate rows.
  • All credentials are fictional / test-only. No real student data.

Usage:
    cd backend
    python -m app.scripts.seed_demo [--reset]

Options:
    --reset     Wipe and re-seed all demo data (org, users, leads).
                Still refuses to run in production.
"""

import asyncio
import sys
import os
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

# ---------------------------------------------------------------------------
# Safety guard — must load settings BEFORE any other app import
# ---------------------------------------------------------------------------
from app.core.config import settings

ENVIRONMENT = settings.ENVIRONMENT
if ENVIRONMENT.lower() == "production":
    print("❌  SAFETY BLOCK: This script cannot run in a production environment.")
    print("    Set ENVIRONMENT=development or staging to seed demo data.")
    sys.exit(1)

# ---------------------------------------------------------------------------
# App imports (after safety check)
# ---------------------------------------------------------------------------
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.core.database import AsyncSessionLocal
from app.core.security import hash_password
from app.models.activity import Activity
from app.models.user import User
from app.models.organisation import Organisation
from app.models.membership import Membership
from app.models.lead import Lead
from app.models.followup_task import FollowupTask

DEMO_ORG_SLUG = "apex-institute"

# ---------------------------------------------------------------------------
# Demo data constants
# ---------------------------------------------------------------------------

DEMO_ORG = {
    "name": "Apex Institute of Technology",
    "slug": DEMO_ORG_SLUG,
    "plan": "growth",
}

DEMO_USERS = [
    {
        "email": "director@apex.demo",
        "password": "Demo@1234",
        "full_name": "Dr. Priya Ramalingam",
        "role": "owner",
    },
    {
        "email": "manager@apex.demo",
        "password": "Demo@1234",
        "full_name": "Suresh Kumar",
        "role": "admission_manager",
    },
    {
        "email": "counsellor@apex.demo",
        "password": "Demo@1234",
        "full_name": "Anitha Selvam",
        "role": "counsellor",
    },
    {
        "email": "auditor@apex.demo",
        "password": "Demo@1234",
        "full_name": "Ramesh Krishnan",
        "role": "auditor",
    },
]

now = datetime.now(timezone.utc)

DEMO_LEADS = [
    # 1. New enquiry — never contacted
    {
        "first_name": "Karthik",
        "last_name": "Sundaram",
        "phone": "+91-98401-10001",
        "email": "karthik.s@demo.com",
        "course_of_interest": "B.Tech Computer Science",
        "source": "Website",
        "status": "New Enquiry",
        "priority": "Hot",
        "score": 85,
        "notes": "Enquired about CSE placements. Very responsive over WhatsApp.",
        "last_contacted_at": None,
        "created_at": now - timedelta(days=3),
    },
    # 2. Overdue follow-up
    {
        "first_name": "Meena",
        "last_name": "Krishnamurthy",
        "phone": "+91-98401-10002",
        "email": "meena.k@demo.com",
        "course_of_interest": "MBA Business Analytics",
        "source": "Education Fair",
        "status": "Contacted",
        "priority": "Warm",
        "score": 70,
        "notes": "Called once, promised to call back after entrance results.",
        "last_contacted_at": now - timedelta(days=7),
        "created_at": now - timedelta(days=10),
    },
    # 3. Hot lead — high interest, now disengaged
    {
        "first_name": "Arjun",
        "last_name": "Nair",
        "phone": "+91-98401-10003",
        "email": "arjun.n@demo.com",
        "course_of_interest": "B.Tech AI & Data Science",
        "source": "Referral",
        "status": "Interested",
        "priority": "Hot",
        "score": 92,
        "notes": "Previously very enthusiastic. Went silent after fee discussion.",
        "last_contacted_at": now - timedelta(days=12),
        "created_at": now - timedelta(days=20),
    },
    # 4. Inactive lead
    {
        "first_name": "Preethi",
        "last_name": "Balaji",
        "phone": "+91-98401-10004",
        "email": "preethi.b@demo.com",
        "course_of_interest": "BCA",
        "source": "Walk-in",
        "status": "Contact Pending",
        "priority": "Cold",
        "score": 35,
        "notes": "Visited campus. Seemed interested but hasn't responded to messages.",
        "last_contacted_at": now - timedelta(days=21),
        "created_at": now - timedelta(days=25),
    },
    # 5. Missed counselling session
    {
        "first_name": "Dinesh",
        "last_name": "Raghunathan",
        "phone": "+91-98401-10005",
        "email": "dinesh.r@demo.com",
        "course_of_interest": "M.Tech VLSI Design",
        "source": "Google Ads",
        "status": "Counselling Scheduled",
        "priority": "Warm",
        "score": 65,
        "notes": "Missed scheduled counselling on 2024-11-25. No response to reschedule.",
        "last_contacted_at": now - timedelta(days=5),
        "created_at": now - timedelta(days=14),
    },
    # 6. Application started but not completed
    {
        "first_name": "Sindhu",
        "last_name": "Venkataraman",
        "phone": "+91-98401-10006",
        "email": "sindhu.v@demo.com",
        "course_of_interest": "B.Tech Electronics",
        "source": "Website",
        "status": "Application Started",
        "priority": "Warm",
        "score": 78,
        "notes": "Started online application 10 days ago. Stopped at document upload.",
        "last_contacted_at": now - timedelta(days=8),
        "created_at": now - timedelta(days=18),
    },
    # 7. Requires immediate counsellor attention
    {
        "first_name": "Bharath",
        "last_name": "Mohan",
        "phone": "+91-98401-10007",
        "email": "bharath.m@demo.com",
        "course_of_interest": "MBA Finance",
        "source": "Facebook Ad",
        "status": "Interested",
        "priority": "Hot",
        "score": 88,
        "notes": "Asked for urgent callback — comparing with two other colleges.",
        "last_contacted_at": now - timedelta(days=1),
        "created_at": now - timedelta(days=5),
    },
    # 8. Potentially lost due to poor follow-up
    {
        "first_name": "Lavanya",
        "last_name": "Sundaresan",
        "phone": "+91-98401-10008",
        "email": "lavanya.s@demo.com",
        "course_of_interest": "B.Sc Data Science",
        "source": "Education Fair",
        "status": "Contacted",
        "priority": "Cold",
        "score": 42,
        "notes": "No follow-up task was ever created. Likely chose a competitor.",
        "last_contacted_at": now - timedelta(days=30),
        "created_at": now - timedelta(days=32),
    },
    # 9. Successfully recovered and admitted
    {
        "first_name": "Vinoth",
        "last_name": "Kumar",
        "phone": "+91-98401-10009",
        "email": "vinoth.k@demo.com",
        "course_of_interest": "B.Tech Mechanical",
        "source": "Walk-in",
        "status": "Admission Confirmed",
        "priority": "Warm",
        "score": 95,
        "notes": "Initially went cold after first contact. Recovery call on day 15 converted him.",
        "last_contacted_at": now - timedelta(days=2),
        "created_at": now - timedelta(days=40),
    },
    # 10. Opted out — must not be contacted
    {
        "first_name": "Ramya",
        "last_name": "Subramaniam",
        "phone": "+91-98401-10010",
        "email": "ramya.sub@demo.com",
        "course_of_interest": "BBA",
        "source": "Website",
        "status": "Not Interested",
        "priority": "Cold",
        "score": 0,
        "notes": "Explicitly requested no further contact. Opted out via WhatsApp.",
        "last_contacted_at": now - timedelta(days=15),
        "created_at": now - timedelta(days=20),
        "is_opted_out": True,
    },
]


async def get_session() -> AsyncSession:
    return AsyncSessionLocal()


async def find_or_create_org(session: AsyncSession) -> Organisation:
    result = await session.execute(
        select(Organisation).where(Organisation.slug == DEMO_ORG_SLUG)
    )
    org = result.scalar_one_or_none()
    if org:
        print(f"  ✓ Organisation already exists: {org.name} (id={org.id})")
        return org

    org = Organisation(
        name=DEMO_ORG["name"],
        slug=DEMO_ORG["slug"],
        plan=DEMO_ORG["plan"],
    )
    session.add(org)
    await session.flush()
    print(f"  + Created organisation: {org.name} (id={org.id})")
    return org


async def find_or_create_user(
    session: AsyncSession,
    org: Organisation,
    user_data: dict[str, Any],
) -> User:
    result = await session.execute(
        select(User).where(User.email == user_data["email"])
    )
    user = result.scalar_one_or_none()
    if user:
        print(f"  ✓ User already exists: {user.email}")
        return user

    hashed = hash_password(user_data["password"])
    user = User(
        email=user_data["email"],
        full_name=user_data["full_name"],
        hashed_password=hashed,
        is_active=True,
        is_verified=True,
    )
    session.add(user)
    await session.flush()

    # Link to org
    result = await session.execute(
        select(Membership).where(
            Membership.user_id == user.id,
            Membership.organisation_id == org.id,
        )
    )
    if not result.scalar_one_or_none():
        member = Membership(
            user_id=user.id,
            organisation_id=org.id,
            role=user_data["role"],
        )
        session.add(member)

    print(f"  + Created user: {user.email} ({user_data['role']})")
    return user


async def find_or_create_lead(
    session: AsyncSession,
    org: Organisation,
    lead_data: dict[str, Any],
    assigned_to_id: Any = None,
    created_by_id: Any = None,
) -> Lead:
    result = await session.execute(
        select(Lead).where(
            Lead.organisation_id == org.id,
            Lead.phone == lead_data["phone"],
        )
    )
    lead = result.scalar_one_or_none()
    if lead:
        print(f"  ✓ Lead already exists: {lead.first_name} {lead.last_name or ''}")
        return lead

    lead = Lead(
        organisation_id=org.id,
        first_name=lead_data["first_name"],
        last_name=lead_data.get("last_name"),
        phone=lead_data["phone"],
        email=lead_data.get("email"),
        course_of_interest=lead_data.get("course_of_interest"),
        source=lead_data.get("source", "Website"),
        status=lead_data.get("status", "New Enquiry"),
        priority=lead_data.get("priority", "Warm"),
        score=lead_data.get("score", 50),
        notes=lead_data.get("notes"),
        assigned_to_id=assigned_to_id,
        created_by_id=created_by_id,
        last_contacted_at=lead_data.get("last_contacted_at"),
        is_opted_out=lead_data.get("is_opted_out", False),
        created_at=lead_data.get("created_at", datetime.now(timezone.utc)),
    )
    session.add(lead)
    await session.flush()

    session.add(
        Activity(
            organisation_id=org.id,
            lead_id=lead.id,
            user_id=created_by_id,
            activity_type="lead_created",
            title=f"Lead captured via {lead.source}",
            description=lead.notes,
        )
    )
    print(f"  + Created lead: {lead.first_name} {lead.last_name or ''} — {lead.status}")
    return lead


async def seed_demo_followups(
    session: AsyncSession,
    org: Organisation,
    leads: list[Lead],
    counsellor: User,
    owner: User,
) -> None:
    """Create idempotent synthetic follow-up tasks (including overdue & completed)."""
    if len(leads) < 9:
        return
    specs = [
        (
            leads[0],
            "Initial callback for B.Tech CSE enquiry",
            "Phone Call",
            now + timedelta(hours=4),
            "Pending",
            "High",
            False,
        ),
        (
            leads[1],
            "Overdue entrance-result follow-up",
            "Phone Call",
            now - timedelta(days=2),
            "Pending",
            "High",
            True,
        ),
        (
            leads[8],
            "Recovery admission confirmation check-in",
            "Phone Call",
            now - timedelta(days=3),
            "Completed",
            "Medium",
            True,
        ),
    ]
    for lead, title, task_type, scheduled_at, status_val, priority, is_recovery in specs:
        existing = await session.execute(
            select(FollowupTask).where(
                FollowupTask.organisation_id == org.id,
                FollowupTask.lead_id == lead.id,
                FollowupTask.title == title,
            )
        )
        if existing.scalar_one_or_none():
            continue
        session.add(
            FollowupTask(
                organisation_id=org.id,
                lead_id=lead.id,
                assigned_to_id=counsellor.id,
                created_by_id=owner.id,
                title=title,
                task_type=task_type,
                scheduled_at=scheduled_at,
                status=status_val,
                priority=priority,
                completed_at=now - timedelta(days=2) if status_val == "Completed" else None,
                completed_by_id=counsellor.id if status_val == "Completed" else None,
                outcome_notes="Confirmed enrollment fee payment." if status_val == "Completed" else None,
                is_recovery=is_recovery,
            )
        )


async def reset_demo_data(session: AsyncSession) -> None:
    """Remove all demo org data for a clean re-seed."""
    result = await session.execute(
        select(Organisation).where(Organisation.slug == DEMO_ORG_SLUG)
    )
    org = result.scalar_one_or_none()
    if not org:
        print("  No existing demo data to reset.")
        return

    # Delete in dependency order
    await session.execute(
        delete(Activity).where(Activity.organisation_id == org.id)
    )
    await session.execute(
        delete(FollowupTask).where(FollowupTask.organisation_id == org.id)
    )
    await session.execute(delete(Lead).where(Lead.organisation_id == org.id))

    members = await session.execute(
        select(Membership.user_id).where(
            Membership.organisation_id == org.id
        )
    )
    user_ids = [row[0] for row in members.all()]
    await session.execute(
        delete(Membership).where(
            Membership.organisation_id == org.id
        )
    )
    for uid in user_ids:
        await session.execute(delete(User).where(User.id == uid))
    await session.execute(delete(Organisation).where(Organisation.id == org.id))
    print("  ✓ Demo data cleared.")


async def main(reset: bool = False) -> None:
    print("\n" + "=" * 60)
    print("  LeadPilot AI — Demo Seed Script")
    print(f"  Environment: {ENVIRONMENT}")
    print("=" * 60)

    async with await get_session() as session:
        async with session.begin():
            if reset:
                print("\n[RESET] Clearing existing demo data...")
                await reset_demo_data(session)

            print("\n[ORG] Setting up institution...")
            org = await find_or_create_org(session)

            print("\n[USERS] Creating demo accounts...")
            users = []
            for user_data in DEMO_USERS:
                u = await find_or_create_user(session, org, user_data)
                users.append(u)

            print("\n[LEADS] Seeding lead scenarios...")
            owner_user = users[0]
            counsellor_user = users[2] if len(users) > 2 else users[0]
            seeded_leads: list[Lead] = []
            for idx, lead_data in enumerate(DEMO_LEADS):
                assigned = counsellor_user.id if idx < 7 else None
                ld = await find_or_create_lead(
                    session,
                    org,
                    lead_data,
                    assigned_to_id=assigned,
                    created_by_id=owner_user.id,
                )
                seeded_leads.append(ld)

            print("\n[FOLLOWUPS] Seeding follow-up tasks...")
            await seed_demo_followups(session, org, seeded_leads, counsellor_user, owner_user)

    print("\n" + "=" * 60)
    print("  ✅  Demo seed complete!")
    print()
    print("  Demo login credentials:")
    print("  ┌─────────────────────────────────────────────────────────┐")
    for u in DEMO_USERS:
        print(f"  │  {u['email']:<35} pw: {u['password']}  │")
    print("  └─────────────────────────────────────────────────────────┘")
    print()
    print("  Institution:  Apex Institute of Technology")
    print(f"  Slug:         {DEMO_ORG_SLUG}")
    print("  Leads seeded: 10 (covering all recovery scenarios)")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    reset_flag = "--reset" in sys.argv
    asyncio.run(main(reset=reset_flag))
