# LeadPilot AI — API Reference

> **Base URL:** `http://localhost:8000/api/v1`  
> **API Version:** v1  
> **Format:** JSON  
> **Docs:** `http://localhost:8000/docs` (Swagger UI) · `http://localhost:8000/redoc`

---

## Table of Contents

1. [Authentication](#authentication)
2. [Auth Endpoints](#auth-endpoints)
3. [Organisation Endpoints](#organisation-endpoints)
4. [User & Membership Endpoints](#user--membership-endpoints)
5. [Error Codes](#error-codes)
6. [Response Envelope](#response-envelope)

---

## Authentication

All protected endpoints require a Bearer token in the `Authorization` header:

```
Authorization: Bearer <access_token>
```

Tokens are obtained via `/auth/login`. Access tokens expire after **30 minutes**; use the refresh endpoint to obtain a new one without re-authenticating.

---

## Auth Endpoints

### `POST /auth/register`

Register a new user and create their organisation in one step.

**Request Body:**

```json
{
  "email": "admin@mitpune.edu.in",
  "password": "SecurePass123!",
  "full_name": "Rahul Sharma",
  "organisation_name": "MIT Pune"
}
```

**Response `201 Created`:**

```json
{
  "user": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "email": "admin@mitpune.edu.in",
    "full_name": "Rahul Sharma",
    "is_verified": false,
    "created_at": "2024-11-17T10:00:00Z"
  },
  "organisation": {
    "id": "660e8400-e29b-41d4-a716-446655441111",
    "name": "MIT Pune",
    "slug": "mit-pune",
    "plan": "starter"
  },
  "tokens": {
    "access_token": "eyJhbGciOiJIUzI1NiJ9...",
    "refresh_token": "eyJhbGciOiJIUzI1NiJ9...",
    "token_type": "bearer"
  }
}
```

**Error responses:** `409` (email already registered), `422` (validation error)

---

### `POST /auth/login`

Authenticate with email and password.

**Request Body:**

```json
{
  "email": "admin@mitpune.edu.in",
  "password": "SecurePass123!"
}
```

**Response `200 OK`:**

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiJ9...",
  "token_type": "bearer",
  "user": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "email": "admin@mitpune.edu.in",
    "full_name": "Rahul Sharma",
    "role": "owner"
  }
}
```

**Error responses:** `401` (invalid credentials), `403` (account inactive)

---

### `POST /auth/refresh`

Exchange a refresh token for a new access token (token rotation).

**Request Body:**

```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiJ9..."
}
```

**Response `200 OK`:**

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiJ9...",
  "token_type": "bearer"
}
```

**Error responses:** `401` (invalid or expired refresh token)

---

### `POST /auth/logout`

🔒 *Requires authentication*

Revoke the current session's refresh token.

**Request Body:** `{}` *(empty)*

**Response `200 OK`:**

```json
{ "message": "Logged out successfully" }
```

---

### `GET /auth/me`

🔒 *Requires authentication*

Return the current authenticated user's profile and active membership.

**Response `200 OK`:**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "admin@mitpune.edu.in",
  "full_name": "Rahul Sharma",
  "is_verified": false,
  "is_active": true,
  "current_membership": {
    "organisation_id": "660e8400-e29b-41d4-a716-446655441111",
    "role": "owner"
  },
  "created_at": "2024-11-17T10:00:00Z"
}
```

---

## Organisation Endpoints

### `GET /organisations/me`

🔒 *Requires authentication*

Get the current user's organisation details.

**Response `200 OK`:**

```json
{
  "id": "660e8400-e29b-41d4-a716-446655441111",
  "name": "MIT Pune",
  "slug": "mit-pune",
  "plan": "starter",
  "settings": null,
  "is_active": true,
  "created_at": "2024-11-17T10:00:00Z",
  "updated_at": "2024-11-17T10:00:00Z"
}
```

---

### `PATCH /organisations/me`

🔒 *Requires authentication · Roles: `owner`, `super_admin`*

Update organisation name or settings.

**Request Body (all fields optional):**

```json
{
  "name": "MIT Pune — Admissions",
  "settings": { "timezone": "Asia/Kolkata" }
}
```

**Response `200 OK`:** Updated organisation object (same schema as GET).

---

### `POST /organisations/invite`

🔒 *Requires authentication · Roles: `owner`, `admission_manager`*

Invite a new user to the organisation by email.

**Request Body:**

```json
{
  "email": "counsellor@mitpune.edu.in",
  "role": "counsellor"
}
```

**Response `201 Created`:**

```json
{
  "id": "770e8400-e29b-41d4-a716-446655442222",
  "email": "counsellor@mitpune.edu.in",
  "role": "counsellor",
  "expires_at": "2024-11-20T10:00:00Z",
  "created_at": "2024-11-17T10:00:00Z"
}
```

**Error responses:** `409` (already a member), `422` (invalid role)

---

### `POST /organisations/invite/accept`

Accept an invitation using the token from the invite email.

**Request Body:**

```json
{
  "token": "abc123xyz...",
  "full_name": "Priya Singh",
  "password": "StrongPass456!"
}
```

**Response `200 OK`:** Tokens + user + organisation (same as register response).

---

### `GET /organisations/members`

🔒 *Requires authentication*

List all active members of the current organisation.

**Query Parameters:**

| Param | Type | Default | Description |
|---|---|---|---|
| `page` | int | 1 | Page number |
| `limit` | int | 20 | Results per page (max 100) |
| `role` | string | — | Filter by role |

**Response `200 OK`:**

```json
{
  "items": [
    {
      "id": "...",
      "user_id": "...",
      "email": "admin@mitpune.edu.in",
      "full_name": "Rahul Sharma",
      "role": "owner",
      "is_active": true,
      "created_at": "2024-11-17T10:00:00Z"
    }
  ],
  "total": 1,
  "page": 1,
  "limit": 20
}
```

---

## User & Membership Endpoints

### `PATCH /users/me`

🔒 *Requires authentication*

Update the current user's profile.

**Request Body (all fields optional):**

```json
{
  "full_name": "Rahul K. Sharma"
}
```

**Response `200 OK`:** Updated user object.

---

### `POST /users/me/change-password`

🔒 *Requires authentication*

Change the authenticated user's password.

**Request Body:**

```json
{
  "current_password": "OldPass123!",
  "new_password": "NewPass456!"
}
```

**Response `200 OK`:**

```json
{ "message": "Password changed successfully" }
```

**Error responses:** `401` (wrong current password), `422` (new password too weak)

---

### `DELETE /organisations/members/{user_id}`

🔒 *Requires authentication · Roles: `owner`, `admission_manager`*

Remove a member from the organisation (soft-deactivates the membership).

**Path Parameters:** `user_id` — UUID of the user to remove.

**Response `200 OK`:**

```json
{ "message": "Member removed successfully" }
```

**Error responses:** `403` (cannot remove yourself or the owner), `404` (member not found)

---

## Error Codes

All errors follow a consistent JSON envelope:

```json
{
  "detail": "Human-readable description of the error",
  "code": "MACHINE_READABLE_CODE",
  "field": "optional_field_name_for_validation_errors"
}
```

| HTTP Status | Code | Description |
|---|---|---|
| `400` | `BAD_REQUEST` | Malformed request |
| `401` | `AUTHENTICATION_ERROR` | Missing, invalid, or expired token |
| `403` | `AUTHORIZATION_ERROR` | Valid token but insufficient permissions |
| `403` | `TENANT_ISOLATION_ERROR` | Cross-tenant access attempt detected |
| `404` | `NOT_FOUND` | Resource does not exist |
| `409` | `CONFLICT` | Duplicate resource (e.g. email already registered) |
| `422` | `VALIDATION_ERROR` | Request body failed schema validation |
| `429` | `RATE_LIMIT_EXCEEDED` | Too many requests (10/min on auth routes) |
| `500` | `INTERNAL_SERVER_ERROR` | Unexpected server error |

---

## Response Envelope

**Success responses** return the resource object directly (no wrapper).

**List responses** use a paginated envelope:

```json
{
  "items": [ ... ],
  "total": 42,
  "page": 1,
  "limit": 20
}
```

**Health check:** `GET /health` → `{ "status": "ok", "version": "0.1.0" }`
