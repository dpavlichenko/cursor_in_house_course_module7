# Cursor course — Module 7

This repository contains two independent **Flask** REST APIs. Each project has its own virtual environment, dependencies, and `README.md` with full detail.

## Projects

### `blog-api`

REST API for blog **posts**, **comments**, **categories**, and **keyword search**, with JWT authentication and Swagger at `/api/docs`. Includes Redis-backed caching for post list/detail, Alembic migrations (including composite indexes), and a pytest suite with coverage targets.

### `customer-support-api`

REST API for a **customer support ticket system** (aligned with `docs/PRD_Customer_Support_System.txt`): tickets, status transitions, assignments, comments, attachments, SLA fields, and role-based access. Swagger at `/api/docs`; optional MailHog for outbound email in development.

---

## External dependencies

These are things to install or run **outside** each project’s virtual environment (`pip install -r requirements.txt`). Development databases default to **SQLite** (no separate server).

| Requirement | `blog-api` | `customer-support-api` |
|-------------|------------|-------------------------|
| **Python 3.11+** | Required | Required |
| **Redis** | Required if you use the default cache (`RedisCache` in `.env`). Not required if you set `CACHE_TYPE=SimpleCache` in `blog-api/.env`. | Not used |
| **SMTP / MailHog** | Not used | Optional: run [MailHog](https://github.com/mailhog/MailHog) (or similar) on `localhost:1025` to capture outbound mail, or set `MAIL_SUPPRESS_SEND=true` in `.env` to skip sending |

### Redis for `blog-api`

The default `.env.example` uses **`CACHE_TYPE=RedisCache`** and **`CACHE_REDIS_URL=redis://localhost:6379/0`**. Redis must be listening before you start the app, unless you switch to `SimpleCache`.

**macOS (Homebrew):**

```bash
brew install redis
brew services start redis    # runs in the background; or: redis-server
```

**Docker:**

```bash
docker run -d --name redis-blog -p 6379:6379 redis:7-alpine
```

**Check that Redis is up:**

```bash
redis-cli ping    # expect PONG
```

To use only in-process caching (no Redis), set in `blog-api/.env`:

```bash
CACHE_TYPE=SimpleCache
```

`pytest` for `blog-api` uses an in-memory cache in the test config, so tests do not require a live Redis server.

---

## Run `blog-api`

**Prerequisites:** Python 3.11+; Redis (see above) or `CACHE_TYPE=SimpleCache`.

```bash
cd blog-api
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # edit DATABASE_URL, JWT_SECRET_KEY, CACHE_* if needed
export FLASK_APP=run.py
export FLASK_ENV=development
flask db upgrade            # apply migrations (optional but recommended)
flask run
```

- Health: `GET http://127.0.0.1:5000/health`
- API docs: `http://127.0.0.1:5000/api/docs`

**Tests:** `pytest` (from `blog-api` with venv activated).

---

## Run `customer-support-api`

**Prerequisites:** Python 3.11+. See **External dependencies** for optional MailHog vs `MAIL_SUPPRESS_SEND`.

```bash
cd customer-support-api
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
export FLASK_APP=run.py
export FLASK_ENV=development
flask run
```

- Health: `GET http://127.0.0.1:5000/health`
- API docs: `http://127.0.0.1:5000/api/docs`

**Tests:** `pytest` (from `customer-support-api` with venv activated).

---

## Running both at once

Both apps default to **port 5000**. Start one on another port, for example:

```bash
flask run --port 5001
```

Use the matching base URL in clients and Swagger.
