# LeadPilot AI — Pilot Onboarding Checklist
**Version 0.3.0 — Ethicbids Technologies**

> This document guides the technical team through onboarding the **first real educational institution** (pilot client) onto LeadPilot AI.

---

## Pre-Onboarding Requirements

### Infrastructure Readiness
- [ ] Backend deployed and reachable at `https://api.<domain>.com`
- [ ] Frontend deployed at `https://app.<domain>.com`
- [ ] PostgreSQL database provisioned (min 2 GB storage for pilot)
- [ ] All Alembic migrations applied (`alembic upgrade head`)
- [ ] `GET /health` returns `{"status":"ok"}`
- [ ] `GET /ready` returns `{"status":"ready","database":"connected"}`
- [ ] HTTPS with valid TLS certificate (Let's Encrypt or managed cert)
- [ ] CORS set to `https://app.<domain>.com` only

### Environment Variables
- [ ] `SECRET_KEY` is a securely generated 64-character random string
- [ ] `DATABASE_URL` points to production PostgreSQL
- [ ] `AI_PROVIDER` is configured (`mock` for pilot, `anthropic` for live)
- [ ] `AI_API_KEY` set if using live AI provider
- [ ] `ENVIRONMENT=production`
- [ ] `CORS_ORIGINS` = pilot frontend domain only
- [ ] `LOG_LEVEL=INFO`

### Client Information Collected
- [ ] Institution full name and logo
- [ ] Primary contact: Admission Director name + email + phone
- [ ] Admission Manager name + email
- [ ] Number of counsellors to onboard
- [ ] Preferred admin email domain
- [ ] Approximate lead volume (per month)
- [ ] Primary language for student messages (English / Tamil / Bilingual)

---

## Step 1 — Create Pilot Organisation

**Who:** Technical admin (Ethicbids team)  
**Where:** Database or Admin API

```bash
# Using the demo seed script (non-production / staging first):
cd backend
python -m app.scripts.seed_demo

# For production: use the API or manual DB entry
# POST /api/v1/organisations/register
```

Required fields:
- `name`: Full institution name (e.g. "Apex Institute of Technology")
- `slug`: URL-safe identifier (e.g. `apex-institute`)
- `plan`: `starter` | `growth` | `enterprise`

> **Note:** The slug cannot be changed after creation.

---

## Step 2 — Create Admin User

```bash
# POST /api/v1/auth/register
{
  "email": "director@apexinstitute.edu.in",
  "password": "SecurePassword@2024",
  "full_name": "Dr. Priya Ramalingam"
}
```

Then assign the `director` role via the organisation member API.

---

## Step 3 — Invite Team Members

For each counsellor / manager, the director will:
1. Navigate to **Settings → Team**
2. Click **Invite Member**
3. Enter the email address and assign the appropriate role:
   - `director` — full access
   - `admission_manager` — manage leads, pipeline, follow-ups
   - `counsellor` — manage own leads and follow-ups
   - `auditor` — read-only view across all data

> Each invited member will receive login credentials via email (Phase 4 feature) or the admin can manually share credentials for the pilot.

---

## Step 4 — Import Initial Leads

The institution will typically have an existing spreadsheet of enquiries.

**Supported CSV format:**
```csv
name,phone,email,course
Karthik Sundaram,9840110001,karthik@email.com,B.Tech CSE
Meena K,9840110002,,MBA
```

**Import steps:**
1. Navigate to **Leads → Import from CSV**
2. Upload the `.csv` file
3. Review the import summary (imported / skipped duplicates / failed)
4. Confirm

> Duplicate detection is automatic — leads with the same phone or email will be flagged.

---

## Step 5 — Configure AI Message Settings

1. Navigate to **AI Assistant → Settings**
2. Select the default language for outreach messages:
   - English (formal)
   - Tamil (இலக்கு மொழி)
   - Bilingual (English + Tamil combined)
3. The AI provider is pre-configured by the technical team
4. Counsellors can generate messages from the **Recovery Hub** per lead

> **Human-in-the-loop:** No messages are sent automatically. All AI-generated messages require a human counsellor to copy and manually send via their WhatsApp Business or email.

---

## Step 6 — Set Up Recovery Intelligence

The Recovery Engine runs on every session automatically.

**To verify recovery scoring:**
1. Navigate to **Recovery Hub**
2. Confirm that leads are appearing in the queue with recovery scores
3. Verify that opted-out leads show score = 0 and have no outreach recommended

**Recovery categories to explain to the client:**
| Category | Description |
|---|---|
| Urgent Recovery | High-score leads inactive for >7 days |
| Follow-up Due | Overdue follow-up tasks |
| Re-engagement | Previously warm leads gone cold |
| Application Recovery | Application started but not completed |
| Counselling Recovery | Missed counselling session |
| Healthy Pipeline | Leads actively progressing |

---

## Step 7 — Walkthrough Training with Admission Team

Schedule a 90-minute onboarding call covering:

### Session A: Core Workflow (30 min)
- [ ] Login and navigation overview
- [ ] Adding a new lead manually
- [ ] Viewing lead details and history
- [ ] Moving a lead through the pipeline (Kanban board)

### Session B: Follow-up Management (20 min)
- [ ] Creating a follow-up task
- [ ] Completing a task with outcome notes
- [ ] Rescheduling a task
- [ ] Viewing overdue and escalated tasks

### Session C: Recovery Intelligence (30 min)
- [ ] Understanding recovery scores
- [ ] Reading the recovery queue
- [ ] Generating a contextual AI message
- [ ] Reviewing and copying the message
- [ ] Logging a recovery action

### Session D: Reports & Analytics (10 min)
- [ ] Dashboard overview (KPI cards)
- [ ] Counsellor performance report
- [ ] Funnel conversion report
- [ ] Recovery ROI scorecard

---

## Step 8 — Data Privacy Briefing

Communicate the following to the institution's data officer:

- [ ] All lead data is scoped to the institution's tenant (never shared between institutions)
- [ ] AI message generation does not send data to external AI providers in mock mode
- [ ] If live AI provider is configured, lead name, course, and situation context are sent — no PAN, Aadhaar, or sensitive financial data
- [ ] Students who opt out are permanently flagged — recovery score becomes 0, no outreach is generated
- [ ] Audit logs record every system action with timestamp and user ID
- [ ] No WhatsApp or SMS messages are dispatched autonomously — human approval required for every message

---

## Step 9 — Pilot Success Metrics (30-Day)

Track these KPIs at the end of the pilot:

| Metric | Target |
|---|---|
| Leads imported and scored | ≥ 100 |
| Recovery actions logged | ≥ 20 |
| AI messages generated | ≥ 15 |
| Follow-up tasks completed | ≥ 50 |
| Admission confirmations via pipeline | ≥ 5 |
| Counsellor login frequency | Daily |

---

## Step 10 — Pilot Sign-off

Before going live (non-demo):
- [ ] Remove all demo seed data (`python -m app.scripts.seed_demo --reset` on staging)
- [ ] Confirm production database is clean
- [ ] Confirm SECRET_KEY is rotated from the development value
- [ ] Confirm AI provider quota is sufficient for expected monthly volume
- [ ] Confirm backup schedule is active (see `docs/deployment.md`)
- [ ] Sign institution data processing agreement (DPA)

---

## Support Contacts (Pilot)

| Role | Contact |
|---|---|
| Technical Support | dev@ethicbids.com |
| Pilot Customer Success | success@ethicbids.com |
| Emergency (data issue) | +91-XXXXX-XXXXX |

---

*Document version: 0.3.0 — Phase 3 Pilot Preparation*  
*Last updated: 2026-11-30*
