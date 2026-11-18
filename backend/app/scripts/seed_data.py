from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal
from app.core.security import hash_password
from app.models.activity import Activity
from app.models.ai_generation import CommunicationTemplate
from app.models.followup_task import FollowupTask
from app.models.lead import Lead
from app.models.membership import Membership
from app.models.organisation import Organisation
from app.models.user import User


async def seed_demo_data():
    print("🌱 Seeding LeadPilot AI realistic educational demo data...")

    async with AsyncSessionLocal() as db:
        # 1. Check if organisation already exists
        org_stmt = select(Organisation).where(Organisation.slug == "apex-institute")
        res = await db.execute(org_stmt)
        existing_org = res.scalar_one_or_none()

        if existing_org:
            print("ℹ️ Organisation 'Apex Institute' already exists. Skipping seed.")
            return

        # 2. Create Organisation
        org = Organisation(
            id=uuid.uuid4(),
            name="Apex Institute of Medical & Engineering Sciences",
            slug="apex-institute",
            plan="business",
            is_active=True,
            settings={
                "state": "Tamil Nadu",
                "city": "Chennai",
                "academic_year": "2026-2027",
            },
        )
        db.add(org)
        await db.flush()

        # 3. Create Users & Memberships
        users_data = [
            (
                "director@apexinstitute.edu.in",
                "Dr. S. K. Narayanan",
                "owner",
            ),
            (
                "manager@apexinstitute.edu.in",
                "Ananya Krishnan",
                "admission_manager",
            ),
            (
                "priya.counsellor@apexinstitute.edu.in",
                "Priya Sundaram",
                "counsellor",
            ),
            (
                "karthik.counsellor@apexinstitute.edu.in",
                "Karthik Ramanathan",
                "counsellor",
            ),
            (
                "auditor@apexinstitute.edu.in",
                "Suresh Babu",
                "viewer",
            ),
        ]

        created_users: dict[str, User] = {}
        password_hash = hash_password("DemoPassword123!")

        for email, full_name, role in users_data:
            user = User(
                id=uuid.uuid4(),
                email=email,
                full_name=full_name,
                hashed_password=password_hash,
                is_verified=True,
                is_active=True,
            )
            db.add(user)
            await db.flush()
            created_users[role] = user

            membership = Membership(
                id=uuid.uuid4(),
                organisation_id=org.id,
                user_id=user.id,
                role=role,
                is_active=True,
            )
            db.add(membership)

        await db.flush()
        priya = created_users["counsellor"]
        karthik = created_users.get("karthik", priya)
        manager = created_users["admission_manager"]
        now = datetime.now(timezone.utc)

        # 4. Realistic Indian Higher Education Student Leads
        leads_data = [
            # Group 1: Confirmed Admissions
            {
                "first_name": "Aarav",
                "last_name": "Mehta",
                "email": "aarav.mehta@gmail.com",
                "phone": "9840123401",
                "course": "NEET MBBS 2-Year Intensive",
                "source": "Meta Ads",
                "status": "Admission Confirmed",
                "priority": "Hot",
                "score": 95,
                "assigned_to": priya.id,
                "created_at": now - timedelta(days=20),
                "last_contacted_at": now - timedelta(days=1),
            },
            {
                "first_name": "Deepika",
                "last_name": "Rajaraman",
                "email": "deepika.raja@yahoo.co.in",
                "phone": "9840123402",
                "course": "B.Tech AI & Data Science",
                "source": "Website",
                "status": "Admission Confirmed",
                "priority": "Hot",
                "score": 90,
                "assigned_to": priya.id,
                "created_at": now - timedelta(days=15),
                "last_contacted_at": now - timedelta(days=2),
            },
            {
                "first_name": "Vignesh",
                "last_name": "Srinivasan",
                "email": "vignesh.srini@gmail.com",
                "phone": "9840123403",
                "course": "JEE Advanced Super-30",
                "source": "Walk-in",
                "status": "Admission Confirmed",
                "priority": "Hot",
                "score": 88,
                "assigned_to": priya.id,
                "created_at": now - timedelta(days=25),
                "last_contacted_at": now - timedelta(days=3),
            },
            # Group 2: Late Stage (Application & Counselling Completed)
            {
                "first_name": "Sanya",
                "last_name": "Verma",
                "email": "sanya.verma@outlook.com",
                "phone": "9840123404",
                "course": "MBA Executive Leadership",
                "source": "Referral",
                "status": "Application Submitted",
                "priority": "Hot",
                "score": 82,
                "assigned_to": priya.id,
                "created_at": now - timedelta(days=10),
                "last_contacted_at": now - timedelta(days=1),
            },
            {
                "first_name": "Manoj",
                "last_name": "Kumar",
                "email": "manoj.k99@gmail.com",
                "phone": "9840123405",
                "course": "UPSC Civil Services Foundation",
                "source": "Education Fair",
                "status": "Counselling Completed",
                "priority": "Hot",
                "score": 78,
                "assigned_to": priya.id,
                "created_at": now - timedelta(days=8),
                "last_contacted_at": now - timedelta(hours=18),
            },
            # Group 3: Mid Stage (Interested & Scheduled)
            {
                "first_name": "Harini",
                "last_name": "Balaji",
                "email": "harini.b@gmail.com",
                "phone": "9840123406",
                "course": "NEET Repeater Batch",
                "source": "Google Ads",
                "status": "Counselling Scheduled",
                "priority": "Warm",
                "score": 65,
                "assigned_to": priya.id,
                "created_at": now - timedelta(days=5),
                "last_contacted_at": now - timedelta(hours=22),
            },
            {
                "first_name": "Rahul",
                "last_name": "Sundaresan",
                "email": "rahul.sundar@gmail.com",
                "phone": "9840123407",
                "course": "B.Tech Computer Science",
                "source": "Website",
                "status": "Contacted",
                "priority": "Warm",
                "score": 55,
                "assigned_to": priya.id,
                "created_at": now - timedelta(days=3),
                "last_contacted_at": now - timedelta(hours=12),
            },
            # Group 4: Missed Enquiries (>24h SLA Breach)
            {
                "first_name": "Divya",
                "last_name": "Swaminathan",
                "email": "divya.swami@gmail.com",
                "phone": "9840123408",
                "course": "NEET MBBS Crash Course",
                "source": "Meta Ads",
                "status": "New Enquiry",
                "priority": "Warm",
                "score": 40,
                "assigned_to": None,
                "created_at": now - timedelta(hours=36),
                "last_contacted_at": None,
            },
            {
                "first_name": "Naveen",
                "last_name": "Chandran",
                "email": "naveen.c@hotmail.com",
                "phone": "9840123409",
                "course": "JEE Main Foundation",
                "source": "Website",
                "status": "Contact Pending",
                "priority": "Warm",
                "score": 35,
                "assigned_to": priya.id,
                "created_at": now - timedelta(hours=48),
                "last_contacted_at": None,
            },
            # Group 5: Stalled Leads (>7 Days Inactivity)
            {
                "first_name": "Keerthana",
                "last_name": "Natarajan",
                "email": "keerthi.nat@gmail.com",
                "phone": "9840123410",
                "course": "Data Science & Analytics",
                "source": "Website",
                "status": "Interested",
                "priority": "Cold",
                "score": 32,
                "assigned_to": priya.id,
                "created_at": now - timedelta(days=16),
                "last_contacted_at": now - timedelta(days=11),
            },
            {
                "first_name": "Praveen",
                "last_name": "Selvaraj",
                "email": "praveen.s@gmail.com",
                "phone": "9840123411",
                "course": "CA Foundation Batch",
                "source": "Referral",
                "status": "Contacted",
                "priority": "Cold",
                "score": 28,
                "assigned_to": priya.id,
                "created_at": now - timedelta(days=22),
                "last_contacted_at": now - timedelta(days=14),
            },
            # Group 6: Dropped / Lost with Reasons
            {
                "first_name": "Karthika",
                "last_name": "Muthusamy",
                "email": "karthika.m@gmail.com",
                "phone": "9840123412",
                "course": "NEET Intensive",
                "source": "Walk-in",
                "status": "Lost",
                "priority": "Cold",
                "score": 10,
                "assigned_to": priya.id,
                "created_at": now - timedelta(days=18),
                "last_contacted_at": now - timedelta(days=15),
                "notes": "[Lost]: Fee structure higher than budget",
            },
            {
                "first_name": "Siddharth",
                "last_name": "Subramanian",
                "email": "sid.subra@gmail.com",
                "phone": "9840123413",
                "course": "JEE Advanced",
                "source": "Meta Ads",
                "status": "Not Interested",
                "priority": "Cold",
                "score": 10,
                "assigned_to": priya.id,
                "created_at": now - timedelta(days=14),
                "last_contacted_at": now - timedelta(days=10),
                "notes": "[Not Interested]: Opted for competitor coaching center",
            },
        ]

        created_leads: list[Lead] = []
        for ld in leads_data:
            lead = Lead(
                id=uuid.uuid4(),
                organisation_id=org.id,
                first_name=ld["first_name"],
                last_name=ld["last_name"],
                email=ld["email"],
                phone=ld["phone"],
                course_of_interest=ld["course"],
                source=ld["source"],
                status=ld["status"],
                priority=ld["priority"],
                score=ld["score"],
                assigned_to_id=ld["assigned_to"],
                created_by_id=manager.id,
                notes=ld.get("notes"),
                is_active=True,
                last_contacted_at=ld["last_contacted_at"],
                created_at=ld["created_at"],
                updated_at=ld["last_contacted_at"] or ld["created_at"],
            )
            db.add(lead)
            created_leads.append(lead)

        await db.flush()

        # 5. Create Follow-up Tasks (including overdue & recovery tasks)
        # Task 1: Overdue Task
        db.add(
            FollowupTask(
                id=uuid.uuid4(),
                organisation_id=org.id,
                lead_id=created_leads[5].id,  # Harini
                assigned_to_id=priya.id,
                created_by_id=manager.id,
                title="Campus Counseling Session Confirmation",
                task_type="Phone Call",
                scheduled_at=now - timedelta(hours=30),  # Lapsed!
                status="Pending",
                priority="High",
                reschedule_count=1,
            )
        )
        # Task 2: Critical Overdue Escalated Task
        db.add(
            FollowupTask(
                id=uuid.uuid4(),
                organisation_id=org.id,
                lead_id=created_leads[9].id,  # Keerthana (Stalled)
                assigned_to_id=priya.id,
                created_by_id=manager.id,
                title="Scholarship Eligibility Counseling",
                task_type="Admission Recovery Call",
                scheduled_at=now - timedelta(hours=54),  # >48h Lapsed!
                status="Pending",
                priority="Urgent",
                is_escalated=True,
                reschedule_count=2,
                escalation_reason="Rescheduled twice and lapsed past 48 hours",
                is_recovery=True,
            )
        )
        # Task 3: Normal Upcoming Task
        db.add(
            FollowupTask(
                id=uuid.uuid4(),
                organisation_id=org.id,
                lead_id=created_leads[4].id,  # Manoj
                assigned_to_id=priya.id,
                created_by_id=manager.id,
                title="Verify 12th Marks Certificate",
                task_type="Document Verification",
                scheduled_at=now + timedelta(hours=4),
                status="Pending",
                priority="Medium",
            )
        )

        # 6. Communication Templates (Bilingual EN/TA)
        templates_data = [
            (
                "Welcome & Curriculum Overview",
                "intro",
                "whatsapp",
                "en",
                "Hello {first_name}, thank you for inquiring about {course} at Apex Institute! Our curriculum counseling desk has reserved a personalized consultation slot for you. Reply STOP to opt out.",
            ),
            (
                "சேர்க்கை ஆலோசனை வரவேற்பு",
                "intro",
                "whatsapp",
                "ta",
                "வணக்கம் {first_name}, அபெக்ஸ் கல்வி நிறுவனத்தில் {course} குறித்து விண்ணப்பித்ததற்கு நன்றி! உங்கள் படிப்பு தொடர்பான ஆலோசனை பெற தகுந்த நேரத்தை தேர்வு செய்யவும். தொடர்பை நிறுத்த STOP என பதிலளிக்கவும்.",
            ),
            (
                "Admission Recovery Sequence",
                "recovery",
                "whatsapp",
                "en",
                "Hello {first_name}, this is the Admissions Office regarding your interest in {course}. We noticed you haven't completed your application yet. Merit scholarship slots close this Friday! Reply STOP to opt out.",
            ),
            (
                "மீண்டும் சேர்க்கை நினைவூட்டல்",
                "recovery",
                "whatsapp",
                "ta",
                "வணக்கம் {first_name}, {course} சேர்க்கை பற்றிய நினைவூட்டல். உதவித்தொகை இடங்கள் இந்த வாரம் முடிவடைகின்றன. உடனடியாக சேர்க்கையை உறுதிப்படுத்த தொடர்பு கொள்ளவும். தொடர்பை நிறுத்த STOP என பதிலளிக்கவும்.",
            ),
        ]

        for name, category, channel, lang, text in templates_data:
            tmpl = CommunicationTemplate(
                id=uuid.uuid4(),
                organisation_id=org.id,
                name=name,
                category=category,
                channel=channel,
                language=lang,
                template_text=text,
                variables=["first_name", "course"],
                is_system=True,
                is_active=True,
            )
            db.add(tmpl)

        # 7. Initial Activities for Timeline
        for lead in created_leads[:5]:
            db.add(
                Activity(
                    id=uuid.uuid4(),
                    organisation_id=org.id,
                    lead_id=lead.id,
                    user_id=manager.id,
                    activity_type="lead_created",
                    title="Student Enquiry Registered",
                    description=f"Enquiry registered for {lead.course_of_interest} from {lead.source}",
                )
            )

        # Add drop activities for lost leads
        db.add(
            Activity(
                id=uuid.uuid4(),
                organisation_id=org.id,
                lead_id=created_leads[11].id,
                user_id=priya.id,
                activity_type="stage_transition",
                title="Pipeline Stage: Lost",
                description="Stage changed from 'Contacted' → 'Lost' (Reason: Fee structure higher than budget)",
                metadata_info={"to_stage": "Lost", "reason": "Fee structure higher than budget"},
            )
        )
        db.add(
            Activity(
                id=uuid.uuid4(),
                organisation_id=org.id,
                lead_id=created_leads[12].id,
                user_id=priya.id,
                activity_type="stage_transition",
                title="Pipeline Stage: Not Interested",
                description="Stage changed from 'Contacted' → 'Not Interested' (Reason: Opted for competitor coaching center)",
                metadata_info={"to_stage": "Not Interested", "reason": "Opted for competitor coaching center"},
            )
        )

        await db.commit()
        print("✅ Demo data seeded successfully for 'Apex Institute of Medical & Engineering Sciences'!")
        print("Director Login: director@apexinstitute.edu.in / DemoPassword123!")
        print("Counsellor Login: priya.counsellor@apexinstitute.edu.in / DemoPassword123!")


if __name__ == "__main__":
    asyncio.run(seed_demo_data())
