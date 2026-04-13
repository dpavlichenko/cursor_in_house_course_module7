# Blog API (Flask)

REST API for posts, comments, categories, and keyword search with JWT authentication. Swagger UI is at `/api/docs`.

**Exercise 2:** Redis-backed caching for post list/detail, cache invalidation on mutations, composite database indexes, and a pytest suite with coverage reporting.

## Setup

```bash
cd blog-api
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # edit DATABASE_URL / JWT_SECRET_KEY / CACHE_* as needed
```

### Redis (caching)

Install and start Redis locally (example: `brew install redis` then `brew services start redis`, or Docker). Default cache URL is `redis://localhost:6379/0` (logical DB **0**; reserve another DB index if you add Celery later).

If you do not want Redis during development, set in `.env`:

```bash
CACHE_TYPE=SimpleCache
```

### Database and migrations

Development defaults to SQLite (`blog.db`). Composite indexes are defined on the models and applied idempotently via Alembic for SQLite (`CREATE INDEX IF NOT EXISTS`).

```bash
export FLASK_APP=run.py
flask db upgrade
```

Tables are still created on startup with `db.create_all()` for convenience; use migrations for production and for index rollout on existing databases.

**Index choices (summary):**

- `posts (category_id, created_at)` — list/filter by category ordered by newest.
- `posts (author_id, created_at)` — author-scoped listings or future filters.
- `comments (post_id, created_at)` — comment threads per post.

**Search** uses `LIKE`/`ILIKE` on title and body; leading-wildcard patterns do not use B-tree indexes well. For production full-text search on PostgreSQL, consider `tsvector` + GIN later.

## Run

```bash
export FLASK_APP=run.py
export FLASK_ENV=development
flask run
```

Health check: `GET http://127.0.0.1:5000/health` → `{"status":"ok"}`.

## Caching behavior

- **Cached:** `GET /api/posts` (keyed by page, optional `category_id`, and a global version counter) and `GET /api/posts/<id>`.
- **Invalidation:** a version counter in the cache is incremented on post create/update/delete and on comment create/delete so list and detail keys move to a new namespace (no need to enumerate every page key).
- **TTL:** default **300** seconds (`CACHE_DEFAULT_TIMEOUT`); mutations invalidate immediately via the version bump.
- **Development:** flush Redis with `redis-cli -n 0 FLUSHDB` (or your GUI) if you need a cold cache.

## Example curl flow

Register and obtain a token:

```bash
curl -s -X POST http://127.0.0.1:5000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"alice@example.com","password":"longsecret1","name":"Alice"}'
```

Create a post (replace `TOKEN`):

```bash
curl -s -X POST http://127.0.0.1:5000/api/posts \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer TOKEN" \
  -d '{"title":"Hello","body":"Post body","category_id":null}'
```

List posts (paginated, 20 per page):

```bash
curl -s "http://127.0.0.1:5000/api/posts?page=1"
```

Search:

```bash
curl -s "http://127.0.0.1:5000/api/search?q=blog"
```

## Tests and coverage

```bash
pytest
```

Uses **SimpleCache** in the test config (no live Redis required). Optional: run integration tests against Redis by switching the testing cache backend if you add those later.

Coverage (application package `app/`, **≥85%** enforced):

```bash
pytest --cov=app --cov-config=.coveragerc --cov-report=term-missing --cov-fail-under=85
```

## Performance measurement (directional goals)

Targets from the course plan (~50% lower median latency on cached GETs vs uncached; ~3× throughput under concurrency) are **not** guarantees: measure on your machine.

**Suggested approach:**

1. **Latency:** warm the cache with a few requests, then compare median response time for `GET /api/posts?page=1` and `GET /api/posts/<id>` before and after `FLUSHDB` (cold vs warm). Use `curl` with timing or `httpx`/a small script.
2. **Throughput:** run `wrk` or **Locust** against the same endpoints with and without caching enabled (e.g. compare `RedisCache` vs `SimpleCache` with a short TTL only for baseline, or document cold vs warm).

Record tool name, concurrency, duration, and hardware/OS in your notes.

## Authorization rules

- **Posts:** create requires JWT; update/delete only by the post author.
- **Comments:** create requires JWT; delete by comment author or post author (`DELETE /api/posts/<post_id>/comments/<comment_id>`).
- **Search:** `q` is required and must be non-empty (otherwise `400`).

Post deletion cascades comments (SQLAlchemy `cascade` on the relationship).
