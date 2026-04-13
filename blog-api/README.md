# Blog API (Flask)

REST API for posts, comments, categories, and keyword search with JWT authentication. Swagger UI is at `/api/docs`.

## Setup

```bash
cd blog-api
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # edit DATABASE_URL / JWT_SECRET_KEY as needed
```

## Run

```bash
export FLASK_APP=run.py
export FLASK_ENV=development
flask run
```

Health check: `GET http://127.0.0.1:5000/health` → `{"status":"ok"}`.

## Database

Development uses SQLite (`blog.db` by default). Tables are created on startup; categories are seeded if empty.

For Alembic migrations:

```bash
export FLASK_APP=run.py
flask db init          # once
flask db migrate -m "init"
flask db upgrade
```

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

## Tests

```bash
pytest
```

## Authorization rules

- **Posts:** create requires JWT; update/delete only by the post author.
- **Comments:** create requires JWT; delete by comment author or post author (`DELETE /api/posts/<post_id>/comments/<comment_id>`).
- **Search:** `q` is required and must be non-empty (otherwise `400`).

Post deletion cascades comments (SQLAlchemy `cascade` on the relationship).
