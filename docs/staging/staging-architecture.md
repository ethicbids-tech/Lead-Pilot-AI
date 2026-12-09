# LeadPilot AI — Staging Architecture
**Date:** 2026-12-08  
**Selected Providers:** Vercel (Frontend) + Render (Backend) + Supabase PostgreSQL 16 (Database) + Resend (Transactional Email)

```mermaid
flowchart LR
    User["Browser"] --> Vercel["Vercel (Next.js 15.5.29)"]
    Vercel -->|HTTPS REST + JWT| Render["Render Web Service (FastAPI Docker)"]
    Render -->|Session Pooler asyncpg + TLS| Supabase["Supabase PostgreSQL 16"]
    Render -->|HTTPS REST API| Resend["Resend Email API"]
    Migrations["Controlled Migration Runner (psycopg2 direct)"] -->|Direct Port 5432| Supabase
```
