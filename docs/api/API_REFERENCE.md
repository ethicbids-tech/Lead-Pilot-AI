# LeadPilot AI — API Reference Summary

Base prefix: `/api/v1` (plus root `/health` and `/ready`). OpenAPI schema is served by FastAPI at `/docs` when `ENVIRONMENT != "production"`.

## Endpoint Groups
- **System:** `GET /health` (`{"status": "ok"}`), `GET /ready` (executes `SELECT 1`, returns `{"status": "ready", "database": "connected"}` or `503`).
- **Auth (`/api/v1/auth`):** `POST /register`, `POST /login`, `POST /refresh`, `GET /me`, `POST /logout`.
- **Users (`/api/v1/users`):** `GET /me`, `PATCH /me`, `POST /me/change-password`, `POST /me/deactivate`.
- **Organisations & Invites (`/api/v1/organisations`):** `POST ""`, `GET ""` / `/me`, `GET /{org_id}`, `PATCH /{org_id}`, `GET /{org_id}/usage`, `PATCH /{org_id}/plan`, `GET /{org_id}/export?format=json|csv`, `GET /{org_id}/members`, `PATCH /{org_id}/members/{member_id}`, `DELETE /{org_id}/members/{member_id}`, `POST /{org_id}/invites`, `GET /{org_id}/invites`, `DELETE /{org_id}/invites/{invite_id}`, `POST /{org_id}/invites/{invite_id}/resend`, `GET /invites/preview`, `POST /invites/accept`.
- **Leads (`/api/v1/leads`):** `POST ""`, `GET ""` (search/filter/pagination), `POST /check-duplicates`, `GET /{lead_id}`, `PATCH /{lead_id}`, `POST /{lead_id}/assign`, `DELETE /{lead_id}`, `POST /import-csv` (5 MB limit), `GET /{lead_id}/activities`, `POST /{lead_id}/activities`.
- **Pipeline (`/api/v1/pipeline`):** `GET /board`, `POST /transition`.
- **Follow-ups (`/api/v1/followups`):** `POST ""`, `GET ""`, `GET /summary`, `GET /{task_id}`, `POST /{task_id}/complete`, `POST /{task_id}/reschedule`, `POST /run-overdue-check`.
- **Recovery Intelligence (`/api/v1/recovery`):** `GET /overview`, `GET /queue`, `GET /leads/{lead_id}`, `GET /analytics`, `POST /leads/{lead_id}/recommendation`, `POST /leads/{lead_id}/actions`, `POST /leads/{lead_id}/generate-message`, `GET /summary`, `GET /missed-leads`, `GET /overdue-tasks`, `GET /stalled-leads`, `GET /counselling-awaiting`, `POST /generate-tasks`, `GET /scores/{lead_id}/explain`, `POST /scores/{lead_id}/recalculate`.
- **AI Assistant (`/api/v1/ai`):** `POST /generate`, `GET /messages`, `PATCH /messages/{message_id}`, `POST /messages/{message_id}/approve`, `GET /usage`, `GET /templates`, `POST /templates`.
- **Reports (`/api/v1/reports`):** `GET /executive`, `GET /funnel`, `GET /sources`, `GET /courses`, `GET /counsellors`, `GET /drop-reasons`, `GET /recovery-impact`.
- **Notifications (`/api/v1/notifications`):** `GET ""`, `POST /sync`, `POST /read-all`, `POST /{notification_id}/read`, `GET /preferences`, `PATCH /preferences`.
