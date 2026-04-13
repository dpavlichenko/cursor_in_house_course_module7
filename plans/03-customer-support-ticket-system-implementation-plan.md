# Implementation Plan: Customer Support Ticket System (from PRD) — Exercise 3

## Relation to Prior Plans

**[Plan #01](./01-blog-api-implementation-plan.md)** and **[Plan #02](./02-blog-api-caching-and-testing-implementation-plan.md)** illustrate the same Flask + SQLAlchemy + Marshmallow + JWT + Swagger stack for a different domain. **This plan** applies that stack to the **Customer Support Ticket System** defined in:

- **Primary reference:** [`docs/PRD_Customer_Support_System.txt`](../docs/PRD_Customer_Support_System.txt)

Implement as a **separate project** (e.g. `customer-support-api/`) unless the course explicitly requires a monorepo. Reuse patterns (application factory, error JSON shape, pytest layout) but keep ticket domain models isolated.

---

## Goals

- Deliver a **Flask REST API** implementing the course scope: ticket lifecycle, validation, ticket numbers, assignment, status transitions, comments (public/internal), priority and **SLA** fields, **RBAC**, and **email notifications** — aligned with the PRD and the exercise deliverables below.
- **Comprehensive validation**, **custom error handling** (PRD §8), and **security** measures (PRD §5.2, §5.3): bcrypt (cost ≥ 12), JWT 24h expiry, rate limiting, input sanitization, safe file handling where attachments are implemented.

---

## Exercise Scope: Functional Requirements

The prompt emphasizes **FR-001 through FR-015** (core ticket management) and additionally requires:

| FR | Topic |
|----|--------|
| FR-001 | Ticket creation with validation |
| FR-002 | Auto-generated ticket numbers `TICK-YYYYMMDD-XXXX` |
| FR-003 | Email confirmation to customer on create |
| FR-004 | Default status `open` on create |
| FR-005 | Admin manual assign |
| FR-006 | Auto-assign (workload, expertise, availability) |
| FR-007 | Email to agent on assignment |
| FR-008 | Status → `assigned` when assigned |
| FR-009 | Reassign |
| FR-010 | Assignment history (timestamp, users) |
| FR-011 | Status enum (incl. `reopened`, etc. per PRD) |
| FR-012 | Valid status transitions only |
| FR-013 | Audit log for status changes |
| FR-014 | Notifications on status change (customer + agent) |
| FR-015 | Customers and agents can add comments |
| FR-016 | Public vs internal comments |
| FR-020 | SLA deadlines per priority |
| FR-021 | Highlight tickets approaching SLA |
| FR-032 | Roles: customer, agent, admin |
| FR-033 | RBAC: own tickets / assigned + queue / full access |
| FR-035 | Email notifications (create, assign, status, comment, SLA) |

**Deferrable** unless the course requires full PRD parity: advanced reporting (FR-029–FR-031), CSV export (FR-028), in-app notifications (FR-036), preferences (FR-037), full dashboard — implement **after** core API + tests unless specified.

---

## Expected Deliverables (Course)

1. **Complete Flask API** with SQLAlchemy **models** (Ticket, User, Comment, Assignment, Attachment, TicketHistory/audit, SLA fields as needed).
2. **Comprehensive validation** (Marshmallow): lengths, enums, email (NFR-015), attachments per PRD (count, size, extensions).
3. **Custom error handling** — PRD §8.1 JSON:

```json
{
  "status": "error",
  "message": "Human-readable error message",
  "code": "ERROR_CODE",
  "errors": {
    "field_name": ["Error detail 1", "Error detail 2"]
  }
}
```

4. **20+ pytest** test cases covering validation, RBAC, transitions, and key flows.
5. **Swagger** documentation for all implemented endpoints; JWT security scheme.
6. **README** with setup (Python version, env vars, DB, migrations, how to run tests, optional mail dev server).

---

## API Alignment (PRD §6)

Implement endpoints from **§6** that support the scope above (extend paths consistently):

**§6.1 Authentication**

- `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`

**§6.2 Tickets**

- `GET /api/tickets` — filters + pagination **20 per page** (FR-027)
- `POST /api/tickets`, `GET/PUT/DELETE /api/tickets/:id` (DELETE admin only)
- `POST /api/tickets/:id/comments`, `GET /api/tickets/:id/comments`
- `PUT /api/tickets/:id/status`, `PUT /api/tickets/:id/priority`, `POST /api/tickets/:id/assign`
- `GET /api/tickets/:id/history`

**§6.3 / §6.4** — Add agents/users/admin routes **as needed** for FR-005, FR-006, FR-032, FR-033 (e.g. list agents, update availability).

---

## Phase 1 — Foundation

1. Application factory, `config.py` (dev/test/prod): `SQLALCHEMY_DATABASE_URI`, `JWT_SECRET_KEY`, mail settings (`MAIL_*` or SMTP URL), upload directory, rate limit config (NFR-007: 100 req/min per user).
2. Dependencies: Flask, Flask-SQLAlchemy, Marshmallow (+ marshmallow-sqlalchemy), Flask-JWT-Extended, bcrypt, Flask-Limiter, Flask-Mail (or SMTP), flask-restx or flasgger.
3. Register global error handlers mapping HTTP status ↔ PRD codes (`VALIDATION_ERROR`, `UNAUTHORIZED`, `FORBIDDEN`, `NOT_FOUND`, `CONFLICT`, `RATE_LIMIT_EXCEEDED`, `INTERNAL_ERROR`).

**Exit criteria:** `GET /health` or `/` returns 200; a forced validation error returns **400** with `code` and `errors`.

---

## Phase 2 — Data Model

Align with PRD §7 and FRs:

| Entity | Notes |
|--------|--------|
| **User** | name, email (unique), password_hash, `role` (customer \| agent \| admin), agent fields: availability, expertise_areas (JSON) |
| **Ticket** | `ticket_number` (unique), subject, description, status, priority, category, customer_email, `assigned_to_id`, SLA timestamps/deadlines, created/updated/resolved/closed |
| **Comment** | `ticket_id`, `user_id`, `content`, `is_internal`, `created_at` |
| **Assignment** | history rows (FR-010) |
| **TicketHistory** | status/priority changes (FR-013) |
| **Attachment** | optional for FR-001; link to ticket/comment |

**FR-002:** Implement centralized `generate_ticket_number()` (race-safe: DB unique constraint + retry).

**FR-012:** Single **transition** function validating `(from_status, to_status)` per PRD rules.

---

## Phase 3 — Validation (Marshmallow)

- Subject **5–200** chars; description **20–5000**; email format; priority/category enums; attachment rules (max 3, 5 MB, allowed extensions) per PRD **Validation Rules**.
- Priority change (FR-024): require **reason** string on `PUT .../priority`.
- Sanitize comment HTML/text (NFR-009, NFR-016).

---

## Phase 4 — Authentication and RBAC

- JWT identity + role checks on every protected route (FR-032, FR-033).
- Customers: own tickets only; agents: assigned + policy for unassigned queue; admins: full access — match PRD **Appendix** / §4 RBAC descriptions.

---

## Phase 5 — Tickets, Assignment, Status, SLA

- Create ticket (FR-001–FR-004); send confirmation email (FR-003) — in dev use **console** mail or MailHog; document in README.
- Manual assign / reassign (FR-005, FR-009); auto-assign (FR-006) using workload + expertise + availability.
- On assign: notify agent (FR-007); set status to `assigned` when appropriate (FR-008).
- Status endpoint: transitions only (FR-012); log history (FR-013); emails (FR-014).
- Compute SLA fields from FR-020 at create and on priority change; scheduled or query-time flags for FR-021; escalation stub or job for FR-022 (minimum: record breach + notify per FR-035).

---

## Phase 6 — Comments

- POST/GET comments (FR-015); **internal** comments excluded from customer-facing responses (FR-016).
- Optional: @mentions and attachments per FR-017–FR-019; email on new comment (FR-018).

---

## Phase 7 — Email Notifications (FR-035)

Implement (or mock in tests with **`record=True`** / stub) for:

- Ticket created (customer)
- Assigned (agent)
- Status changed (customer + agent)
- New comment (relevant parties)
- SLA approaching / missed (agent + admin)

---

## Phase 8 — Swagger and README

- Document request/response schemas, auth header, and error format.
- README: clone, `python -m venv`, `pip install -r requirements.txt`, env vars, `flask db upgrade`, run app, run `pytest`, optional Redis/mail notes.

---

## Phase 9 — Testing (20+ Cases)

Suggested groups:

- Validation errors (email, priority, subject length) → **400** + `errors`
- RBAC: customer cannot read others’ tickets → **403/404** policy
- Ticket create → **201**, `ticket_number` matches pattern
- Status transition valid vs invalid
- Assign / reassign creates Assignment rows
- Comment public vs internal visibility
- Priority change requires reason
- Auth: missing token → **401**

Use `pytest` + fixtures for app, client, JWT headers per role (customer, agent, admin).

**Exit criteria:** **≥20** tests; critical paths covered; CI-ready command documented.

---

## PRD Timeline Cross-Reference (§11)

Use as sequencing hint: **Auth + ticket CRUD + status + email** first; then assignment, comments, SLA; then reporting/dashboard if required.

---

## Risks and Scope Control

- **Email in tests:** use app config that captures messages or mocks `send_mail`.
- **Full FR-025–FR-028** search/export can follow core FR-001–FR-015 if time-boxed; document what is implemented.

---

## Document Index

| Document | Path |
|----------|------|
| Product requirements | `docs/PRD_Customer_Support_System.txt` |
| Blog API (parallel exercise) | `plans/01-blog-api-implementation-plan.md` |
| Blog caching & tests | `plans/02-blog-api-caching-and-testing-implementation-plan.md` |
| This plan (Exercise 3) | `plans/03-customer-support-ticket-system-implementation-plan.md` |
