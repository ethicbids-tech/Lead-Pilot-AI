# LeadPilot AI — Database Schema Reference

> **Version:** 0.1 · **Engine:** PostgreSQL 16 · **ORM:** SQLAlchemy 2.0

---

## Table of Contents

1. [Milestone 1 Tables](#milestone-1-tables)
2. [Future Tables Preview](#future-tables-preview)
3. [RLS Policy Explanations](#rls-policy-explanations)
4. [Index Strategy](#index-strategy)

---

## Milestone 1 Tables

### `organisations`

Represents a tenant (a college, university, or coaching institute).

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `uuid` | PK, default `gen_random_uuid()` | Unique tenant identifier |
| `name` | `varchar(255)` | NOT NULL | Display name of the institution |
| `slug` | `varchar(100)` | NOT NULL, UNIQUE, indexed | URL-safe identifier (e.g. `mit-pune`) |
| `plan` | `varchar(50)` | NOT NULL, default `'starter'` | Subscription plan: `starter`, `growth`, `business` |
| `settings` | `jsonb` | nullable | Plan-specific config and feature flags |
| `is_active` | `boolean` | NOT NULL, default `true` | Soft-delete / suspension flag |
| `created_at` | `timestamptz` | NOT NULL, default `now()` | Record creation timestamp (UTC) |
| `updated_at` | `timestamptz` | NOT NULL, default `now()` | Last update timestamp (UTC) |

**Plan limits (enforced at service layer):**

| Plan | Max Leads | Max Users | AI Generations/month |
|---|---|---|---|
| `starter` | 500 | 3 | 100 |
| `growth` | 2,000 | 10 | 500 |
| `business` | 10,000 | 50 | 2,000 |

---

### `users`

Represents a human user. Users are **global** (not per-tenant); membership records link users to organisations.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `uuid` | PK, default `gen_random_uuid()` | Unique user identifier |
| `email` | `varchar(255)` | NOT NULL, UNIQUE, indexed | Login email address |
| `full_name` | `varchar(255)` | NOT NULL | Display name |
| `hashed_password` | `text` | NOT NULL | bcrypt hash (cost 12) |
| `is_verified` | `boolean` | NOT NULL, default `false` | Email verification flag |
| `is_active` | `boolean` | NOT NULL, default `true` | Account active flag |
| `created_at` | `timestamptz` | NOT NULL, default `now()` | Record creation timestamp (UTC) |
| `updated_at` | `timestamptz` | NOT NULL, default `now()` | Last update timestamp (UTC) |

---

### `memberships`

Junction table linking users to organisations with an assigned role. A user may belong to multiple organisations.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `uuid` | PK, default `gen_random_uuid()` | Unique membership identifier |
| `organisation_id` | `uuid` | FK → `organisations.id`, indexed | Tenant reference |
| `user_id` | `uuid` | FK → `users.id`, indexed | User reference |
| `role` | `varchar(50)` | NOT NULL | RBAC role (see below) |
| `is_active` | `boolean` | NOT NULL, default `true` | Membership active flag |
| `created_at` | `timestamptz` | NOT NULL, default `now()` | When membership was created |

**Unique constraint:** `(organisation_id, user_id)` — one active membership per user per org.

**Role values:**

| Role | Description |
|---|---|
| `super_admin` | Ethicbids staff; full platform access |
| `owner` | Org owner; all actions + billing |
| `admission_manager` | Manage leads, pipeline, team |
| `counsellor` | Own leads and tasks only |
| `viewer` | Read-only across the org |

---

### `organisation_invites`

Tracks pending email invitations to join an organisation.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `uuid` | PK, default `gen_random_uuid()` | Unique invite identifier |
| `organisation_id` | `uuid` | FK → `organisations.id`, indexed | Org that issued the invite |
| `email` | `varchar(255)` | NOT NULL | Invitee's email address |
| `role` | `varchar(50)` | NOT NULL | Role to assign on acceptance |
| `token` | `varchar(255)` | NOT NULL, UNIQUE, indexed | Signed invite token (URL-safe) |
| `is_used` | `boolean` | NOT NULL, default `false` | Whether invite has been accepted |
| `expires_at` | `timestamptz` | NOT NULL | Token expiry (typically 72h from creation) |
| `created_at` | `timestamptz` | NOT NULL, default `now()` | Invite creation timestamp |

---

### `audit_logs`

Immutable event log for all significant actions within a tenant.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `uuid` | PK, default `gen_random_uuid()` | Unique log entry identifier |
| `organisation_id` | `uuid` | FK → `organisations.id`, indexed | Tenant context |
| `user_id` | `uuid` | FK → `users.id`, nullable | Actor (null for system events) |
| `action` | `varchar(100)` | NOT NULL | Action verb (e.g. `user.login`, `lead.create`) |
| `resource_type` | `varchar(100)` | NOT NULL | Resource kind (e.g. `user`, `lead`, `membership`) |
| `resource_id` | `uuid` | nullable | ID of the affected resource |
| `before_state` | `jsonb` | nullable | Snapshot of the resource before the action |
| `after_state` | `jsonb` | nullable | Snapshot of the resource after the action |
| `ip_address` | `varchar(45)` | nullable | Client IP (IPv4 or IPv6) |
| `created_at` | `timestamptz` | NOT NULL, default `now()` | When the event occurred (UTC) |

> **Note:** Audit logs are **append-only**. No `UPDATE` or `DELETE` operations are permitted on this table.

---

## Future Tables Preview

The following tables will be introduced in later milestones:

| Table | Milestone | Description |
|---|---|---|
| `leads` | M2 | Prospective student records (name, email, phone, source, score) |
| `pipeline_stages` | M2 | Org-specific Kanban columns (e.g. New, Contacted, Visited, Enrolled) |
| `lead_stage_history` | M2 | Tracks stage transitions for each lead |
| `followup_tasks` | M2 | Scheduled tasks assigned to counsellors for a lead |
| `activities` | M2 | Communication log per lead (call, email, WhatsApp) |
| `lead_scores` | M3 | AI-generated scores and reasoning per lead |
| `email_templates` | M4 | Reusable email bodies per org |
| `whatsapp_templates` | M4 | WhatsApp Business template messages |
| `campaigns` | M4 | Bulk outreach campaigns targeting lead segments |
| `integrations` | M6 | OAuth tokens and config for external integrations |
| `webhooks` | M6 | Registered webhook endpoints and delivery logs |

---

## RLS Policy Explanations

Row-Level Security (RLS) adds a **database-level** enforcement layer that complements application-layer tenant checks.

### How It Works

Before any query executes, the FastAPI backend sets a session-local variable:

```sql
SET LOCAL app.organisation_id = '<uuid>';
```

RLS policies on each table then reference this variable:

```sql
-- organisations: a tenant can only see their own row
CREATE POLICY tenant_isolation ON organisations
  FOR ALL USING (id = current_setting('app.organisation_id')::uuid);

-- memberships: restricted to current org
CREATE POLICY membership_isolation ON memberships
  FOR ALL USING (organisation_id = current_setting('app.organisation_id')::uuid);

-- audit_logs: append-only; select restricted to own org
CREATE POLICY audit_read ON audit_logs
  FOR SELECT USING (organisation_id = current_setting('app.organisation_id')::uuid);

CREATE POLICY audit_insert ON audit_logs
  FOR INSERT WITH CHECK (organisation_id = current_setting('app.organisation_id')::uuid);
```

### Superuser Bypass

The `super_admin` role uses a service role key (Supabase) or a Postgres role with `BYPASSRLS` to access cross-tenant data for support and analytics purposes.

---

## Index Strategy

| Table | Index | Type | Purpose |
|---|---|---|---|
| `organisations` | `slug` | B-tree UNIQUE | Fast lookup by subdomain / slug |
| `users` | `email` | B-tree UNIQUE | Login lookup |
| `memberships` | `organisation_id` | B-tree | Filter members by org |
| `memberships` | `user_id` | B-tree | Find all orgs for a user |
| `memberships` | `(organisation_id, user_id)` | B-tree UNIQUE | Enforce unique membership |
| `organisation_invites` | `token` | B-tree UNIQUE | Invite token lookup |
| `organisation_invites` | `organisation_id` | B-tree | List org's pending invites |
| `audit_logs` | `organisation_id` | B-tree | Filter logs by tenant |
| `audit_logs` | `created_at` | B-tree DESC | Time-range queries |
| `audit_logs` | `(organisation_id, created_at)` | Composite | Paginated audit log per tenant |
