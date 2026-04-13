# Implementation Plan: Blog API — Caching, Indexes, and Testing (Exercise 2)

## Relation to Plan #01

**[Plan #01](./01-blog-api-implementation-plan.md)** defines the Flask Blog API (auth, posts, comments, categories, search, pagination). **This plan** assumes that baseline exists and focuses on:

- **Redis** caching (Flask-Caching or equivalent)
- **Cache invalidation** on post/comment mutations
- **Database indexes** for list/search hot paths
- **pytest** suite: **15+ test cases**, **≥85%** line coverage on the application package
- **Performance goals:** ~**50%** reduction in typical read latency and ~**3×** concurrent throughput vs uncached baseline (measure on your hardware; targets are directional)

---

## Goals

1. Install and configure **Redis**-backed cache for the Flask app.
2. **Cache** post listings (`GET /api/posts`) and individual posts (`GET /api/posts/<id>`) where safe.
3. **Invalidate** or refresh cache on post create/update/delete and on comment operations that affect post payloads (if responses embed comment counts, etc.).
4. Add **composite/single-column indexes** aligned with real queries (pagination, author, category, search).
5. Reach **≥85%** coverage with **`pytest`** + **`pytest-cov`** (and `pytest-flask` as needed).

---

## Prerequisites

- Redis reachable at `redis://localhost:6379` (or URL from env) for cache.
- Add to `requirements.txt`: `Flask-Caching`, `redis`, `pytest`, `pytest-cov`, `pytest-flask` (optional: `fakeredis` for tests without live Redis).

---

## Phase 1 — Redis and Flask-Caching

### 1.1 Configuration

- Initialize `Cache` in the application factory with `CACHE_TYPE=redis` and connection settings from `config.py` / env (`CACHE_REDIS_URL` or host/port/db).
- Use a **separate Redis logical DB** from any future Celery broker if both run locally (e.g. `/0` cache, `/1` broker).

### 1.2 What to cache

| Endpoint | Strategy |
|----------|----------|
| `GET /api/posts` | Cache keyed by **page**, **category filter**, and any variant that changes the response; include **version** or **tenant** if multi-user public feeds differ |
| `GET /api/posts/<id>` | Cache per `post_id` |

**Critical:** If listing is **per-user** (e.g. only own posts), cache keys **must include `user_id`** from JWT. For a **global** public list, a shared key is fine but must **invalidate on any post change** that affects that list.

### 1.3 Invalidation

On **POST/PUT/DELETE** `/api/posts` and **POST/DELETE** comments (and any PUT affecting post):

- Delete known keys or use a **cache version bump** (e.g. global `posts:list:v{n}`) to avoid enumerating all pages.
- Centralize invalidation in a small `cache_service` module or service layer to avoid scattered bugs.

**Exit criteria:** After a mutation, the next `GET` reflects new data without stale reads beyond TTL.

---

## Phase 2 — Database Indexes

Add indexes based on actual `WHERE` / `ORDER BY` clauses, for example:

| Table | Suggested index (adjust to your column names) |
|-------|-----------------------------------------------|
| `posts` | `(created_at DESC)` or `(category_id, created_at)` if filtered by category |
| `posts` | `(author_id, created_at)` if filtering by author |
| `comments` | `(post_id, created_at)` for per-post comment lists |

- Generate **Alembic/Flask-Migrate** migrations; avoid only `db.create_all()` for production.
- For **search** (`/api/search?q=`), if using `LIKE '%term%'`, indexes on `title`/`body` help less; consider **Postgres** `GIN`/`tsvector` later — document current approach.

**Exit criteria:** Migrations apply cleanly; explain index choices in README.

---

## Phase 3 — Query Optimization (Optional but Recommended)

- Use **`joinedload`** / **`selectinload`** on post detail if you eager-load author, category, or comment counts to avoid N+1.
- Keep response times stable under load when combined with caching.

---

## Phase 4 — Testing (15+ Cases, ≥85% Coverage)

### 4.1 Layout

```
tests/
├── conftest.py       # app, client, auth_headers, optional redis mock
├── test_auth.py
├── test_posts.py
├── test_comments.py
├── test_categories_search.py
├── test_cache.py     # invalidation / cache behavior
└── test_validation.py
```

### 4.2 Minimum test ideas (expand to ≥15)

| # | Area | Example assertion |
|---|------|-------------------|
| 1–2 | Auth | Register success; login returns token |
| 3–4 | Posts | Create post; list paginated (per_page 20) |
| 5–6 | Posts | Get by id; update forbidden for non-owner (if applicable) |
| 7–8 | Comments | Create comment; list comments |
| 9 | Search | `q=` returns expected hit |
| 10 | Validation | Bad payload → **400** |
| 11–12 | Cache | After post update, cached detail/list not stale (or key invalidated) |
| 13 | Unauthorized | Missing JWT → **401** on protected route |
| 14–15+ | Categories / delete / edge cases | As needed |

Use **fakeredis** or mock `cache.delete` if CI cannot run Redis; document when integration tests require live Redis.

### 4.3 Coverage

```bash
pytest --cov=app --cov-report=term-missing --cov-fail-under=85
```

Exclude `migrations/` and virtualenv via `.coveragerc` if needed.

**Exit criteria:** At least **15** tests; coverage **≥85%** on `app/`.

---

## Phase 5 — Measuring Performance Goals

**Goals (directional):**

1. **~50%** lower median latency on cached `GET /api/posts` and `GET /api/posts/<id>` vs uncached baseline (same hardware, warm vs cold cache documented).
2. **~3×** more successful requests per second under simple concurrency (e.g. `locust`, `wrk`, or threaded client) — compare before/after caching + indexes.

Record methodology in README (tool, duration, concurrency level). Numbers are **not** guarantees without measurement.

---

## Phase 6 — Documentation

- README: install Redis, set `CACHE_REDIS_URL`, run app, run tests, run coverage.
- Note cache TTL defaults and how to flush Redis in development.

---

## Risks and Notes

- **Cache stampede:** consider short TTL + invalidation; avoid thundering herd on popular keys if traffic spikes.
- **SQLite vs Postgres:** index behavior differs; run integration tests against target DB in CI if production uses Postgres.

---

## Document Index

| Document | Path |
|----------|------|
| Blog API baseline (Exercise 1) | `plans/01-blog-api-implementation-plan.md` |
| This plan (Exercise 2) | `plans/02-blog-api-caching-and-testing-implementation-plan.md` |
| Customer support PRD implementation | `plans/03-customer-support-ticket-system-implementation-plan.md` |
