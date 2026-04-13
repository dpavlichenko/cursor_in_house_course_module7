# Customer Support Ticket API (Flask)

Flask REST API for the **Customer Support Ticket System** (course Exercise 3), aligned with `docs/PRD_Customer_Support_System.txt`.

## Stack

- Flask, SQLAlchemy, Marshmallow, Flask-JWT-Extended (24h JWT, role in claims)
- bcrypt (cost **12**), Flask-Limiter (default **100/min** per user/IP via `RATELIMIT_DEFAULT`), Flask-Mail, bleach for comment sanitization
- flask-restx Swagger at **`/api/docs`** (Authorize: `Bearer <token>`)
- PRD §8.1 JSON errors: `status`, `message`, `code`, `errors`

## Setup

**Python 3.11+** recommended.

```bash
cd customer-support-api
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Database

Default development DB: SQLite `support.db`. Tables are created on startup (`db.create_all()`).

For Alembic (optional):

```bash
export FLASK_APP=run.py
flask db init    # once
flask db migrate -m "init"
flask db upgrade
```

## Email (development)

Use [MailHog](https://github.com/mailhog/MailHog) or similar SMTP sink:

```bash
docker run -p 1025:1025 -p 8025:8025 mailhog/mailhog
```

Defaults in `config.py` target `localhost:1025`. Set `MAIL_SUPPRESS_SEND=true` to disable sending (tests use this).

## Run

```bash
export FLASK_APP=run.py
export FLASK_ENV=development
flask run
```

- Health: `GET /health`
- Swagger: `http://127.0.0.1:5000/api/docs`

## Tests

```bash
pytest
```

The test app seeds **customer**, **agent**, and **admin** users (`cust@example.com`, `agent@example.com`, `admin@example.com` / password `password12`).

**CI-style command:** `pytest -v`

## Implemented scope (summary)

- **Tickets:** create (TICK-YYYYMMDD-XXXX), list/filter/pagination (20/page), get/update, delete (**admin** only)
- **Status** transitions per PRD FR-012 (incl. reopen within 7 days of close), history audit rows
- **Priority** change with **reason** (agents/admins)
- **Assignment** history, manual assign (admin; agent self-assign from **open** queue), **auto-assign** (workload + expertise + availability)
- **Comments:** public vs **internal** (hidden from customers on GET)
- **Attachments:** `POST /api/tickets/:id/attachments` (max 3 per ticket, 5 MB, allowed extensions per PRD)
- **SLA:** response/resolution due times from priority; `sla_at_risk` on ticket JSON; breach / approaching notifications on read
- **RBAC:** customer (own tickets), agent (assigned + unassigned queue), admin (full)
- **Users/agents/admin** routes per plan (`/api/users`, `/api/agents`, `/api/admin/dashboard`)

Deferred / partial vs full PRD: advanced reporting/export (FR-028–FR-031), in-app notifications (FR-036), full dashboard analytics—extend as needed.

## Security notes

- Passwords: bcrypt cost ≥ 12 (`app/utils/passwords.py`)
- JWT: 24h expiry; protected routes use `@jwt_required()` and role checks
- Rate limiting: `RATELIMIT_DEFAULT` (Flask-Limiter reads app config)
- Comment HTML stripped via bleach

## Performance measurement

Directional goals (latency/throughput) from the course should be measured on your hardware; not hardcoded here.
