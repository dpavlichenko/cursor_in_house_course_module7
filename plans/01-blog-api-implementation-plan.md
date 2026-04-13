# Implementation Plan: Blog API (Flask)

## Goals

- Flask REST API for a **blogging platform** with **JWT authentication**, **post CRUD**, **comments** (create, read, delete), **categories**, **keyword search**, and **pagination** (20 posts per page).
- Stack: **SQLAlchemy**, **Marshmallow** (validation), **Swagger UI** (e.g. flask-restx or flasgger), **Flask-JWT-Extended** (or equivalent JWT flow).
- **Consistent error handling** and server-side validation on all inputs.

---

## Required API Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| `POST` | `/api/auth/register` | Register user |
| `POST` | `/api/auth/login` | Login; return JWT |
| `GET` | `/api/posts` | List posts (paginated, 20 per page) |
| `POST` | `/api/posts` | Create post (authenticated) |
| `GET` | `/api/posts/<id>` | Get single post |
| `PUT` | `/api/posts/<id>` | Update post (author or policy you define) |
| `DELETE` | `/api/posts/<id>` | Delete post |
| `POST` | `/api/posts/<id>/comments` | Add comment |
| `GET` | `/api/posts/<id>/comments` | List comments |
| `GET` | `/api/categories` | List categories |
| `GET` | `/api/search?q=keyword` | Search posts by keyword |

**Note:** If comments support delete, expose `DELETE /api/posts/<post_id>/comments/<comment_id>` (or nested resource) and document authorization (author vs post owner).

---

## Expected Project Structure

```
blog-api/
├── app/
│   ├── __init__.py          # Application factory, extensions
│   ├── models/              # User, Post, Comment, Category
│   ├── routes/              # Blueprints: auth, posts, comments, categories, search
│   ├── schemas/             # Marshmallow schemas
│   └── utils/               # Auth helpers, pagination helpers
├── config.py
├── requirements.txt
└── run.py
```

---

## Phase 1 — Project Skeleton and Configuration

1. **`run.py`** — Entrypoint: `create_app()` then `app.run()` or `flask run`.
2. **`config.py`** — `DevelopmentConfig`, `ProductionConfig`, `TestingConfig` with `SECRET_KEY`, `SQLALCHEMY_DATABASE_URI`, JWT (`JWT_SECRET_KEY`, token expiry), `SQLALCHEMY_TRACK_MODIFICATIONS = False`.
3. **`app/__init__.py`** — Application factory `create_app(config_name)` that:
   - Loads configuration
   - Initializes `db` (SQLAlchemy), `ma` (Marshmallow), JWT, optional CORS
   - Registers blueprints under `/api`
   - Registers Swagger (flask-restx or flasgger)
   - Registers global error handlers (see Phase 7)
4. **Packages** with `__init__.py`: `app/models/`, `app/routes/`, `app/schemas/`, `app/utils/`.
5. **`requirements.txt`** — e.g. Flask, Flask-SQLAlchemy, marshmallow, marshmallow-sqlalchemy, Flask-JWT-Extended, python-dotenv, flask-restx *or* flasgger, Werkzeug (password hashing).
6. **`.env.example`** — `FLASK_APP`, `DATABASE_URL`, `JWT_SECRET_KEY`.

**Exit criteria:** `flask run` starts; health or root returns 200; Swagger UI loads (may be sparse initially).

---

## Phase 2 — Database Models (SQLAlchemy)

| Model | Purpose |
|--------|--------|
| **User** | `id`, `email` (unique), `password_hash`, `name` (or `username`), `created_at` |
| **Category** | `id`, `name` (unique), optional `slug` |
| **Post** | `id`, `title`, `body`, `author_id` (FK → User), `category_id` (FK → Category, nullable if allowed), `created_at`, `updated_at` |
| **Comment** | `id`, `post_id` (FK), `user_id` (FK, optional for anonymous if out of scope — default: authenticated), `content`, `created_at` |

**Design choices:**

- Passwords: Werkzeug `generate_password_hash` / `check_password_hash`.
- Enforce **delete** rules: deleting a post may cascade-delete comments or block delete until comments removed — document the rule.

**Exit criteria:** Migrations (`flask db migrate` / `upgrade`) or `db.create_all()` in dev; no circular imports.

---

## Phase 3 — Marshmallow Schemas (`app/schemas/`)

- **User:** register (email, password, name); login (email, password); dump excludes `password_hash`.
- **Post:** create/update with title/body/category_id validation; dump with author and category nested or by id.
- **Comment:** create with content length limits; dump with user info.
- **Category:** create (if admin-only or seed-only — align with `GET /api/categories`).
- **Pagination:** shared schema or helper for `{ "items": [...], "page": 1, "per_page": 20, "total": N }`.

**Exit criteria:** Invalid payloads return **400** with structured JSON errors (see Phase 7).

---

## Phase 4 — JWT Authentication

- **`POST /api/auth/register`** — Validate, hash password, create user; return user payload and optionally access token (be consistent).
- **`POST /api/auth/login`** — Verify credentials; issue JWT (`sub` = user id as string).
- **Protect** post create/update/delete and comment create/delete with `@jwt_required()` and load current user for ownership checks.

**Exit criteria:** Valid login returns **200** + `access_token`; invalid credentials **401**.

---

## Phase 5 — Posts, Categories, Comments, Search

**Posts**

- **`GET /api/posts`** — Paginate **20 per page**; query params: `page`, optional `category_id`; order by `created_at` desc (or documented default).
- **`POST /api/posts`** — Authenticated; set `author_id` from JWT.
- **`GET/PUT/DELETE /api/posts/<id>`** — GET public or authenticated per policy; PUT/DELETE restricted to author (or admin) — document in Swagger.

**Comments**

- **`POST /api/posts/<id>/comments`** — Authenticated; validate post exists.
- **`GET /api/posts/<id>/comments`** — List comments (chronological).
- **`DELETE`** — If required: only comment author and/or post author; return **403**/**404** appropriately.

**Categories**

- **`GET /api/categories`** — List all categories.
- Seed categories via migration/script or `POST` (admin-only) — pick one and document.

**Search**

- **`GET /api/search?q=keyword`** — Search post **title** and/or **body** (SQL `ILIKE` or full-text if you extend scope); support empty `q` with **400** or return empty list — document behavior.

**Exit criteria:** All endpoints in the table behave per authorization rules; pagination always uses `per_page=20` default.

---

## Phase 6 — Swagger UI

- Document every endpoint with request/response models and status codes.
- Security scheme: `Authorization: Bearer <token>` for protected routes.
- Example query for `/api/search?q=blog`.

**Exit criteria:** Full flow executable from Swagger: register → login → Authorize → create post → comment → search.

---

## Phase 7 — Error Handling (Consistent JSON)

- Handlers for **400**, **401**, **403**, **404**, **422** (validation), **500**.
- Unify Marshmallow errors to a single shape, e.g. `{ "error": "...", "details": { "field": ["..."] } }` or match downstream Exercise 3 PRD style if you standardize later.
- JWT errors → **401** with clear message.

---

## Phase 8 — Testing and Manual Checklist (Baseline)

**Recommended before Exercise 2:**

- `pytest` + `pytest-flask`, in-memory SQLite, `TESTING` config.
- Smoke tests: register, login, create post, list posts with pagination.

**Manual checklist:**

1. Register → login → Bearer token  
2. Create post → GET list (page size 20) → GET detail  
3. Add comment → list comments  
4. Search with `q`  
5. Invalid body → **400**

**Exit criteria:** Core happy path works; optional automated tests green.

---

## Suggested Build Order (Summary)

1. Skeleton + config + `requirements.txt`  
2. Models + migrations  
3. Schemas  
4. Auth routes + JWT  
5. Posts CRUD + pagination  
6. Comments + categories + search  
7. Swagger + error handlers  
8. README with curl examples  

---

## Relation to Next Plan

**[Plan #02](./02-blog-api-caching-and-testing-implementation-plan.md)** adds Redis caching, cache invalidation, database indexes, **15+ pytest** cases, and **≥85%** coverage on top of this API.

---

## Technology Choices to Decide Up Front

- **Swagger:** flask-restx *or* flasgger  
- **Comment delete:** endpoint path and permission model  
- **Search:** simple `LIKE` vs Postgres full-text (defer if SQLite-only for dev)

---

## Document Index

| Document | Path |
|----------|------|
| Caching & testing (Exercise 2) | `plans/02-blog-api-caching-and-testing-implementation-plan.md` |
| This plan (Exercise 1) | `plans/01-blog-api-implementation-plan.md` |
