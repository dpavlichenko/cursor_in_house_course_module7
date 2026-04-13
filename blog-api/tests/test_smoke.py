import json


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.get_json()["status"] == "ok"


def test_register_login_create_post_list_pagination(client):
    r = client.post(
        "/api/auth/register",
        data=json.dumps(
            {
                "email": "writer@example.com",
                "password": "secretpass",
                "name": "Writer",
            }
        ),
        content_type="application/json",
    )
    assert r.status_code == 201
    token = r.get_json()["access_token"]

    r = client.post(
        "/api/auth/login",
        data=json.dumps(
            {"email": "writer@example.com", "password": "secretpass"}
        ),
        content_type="application/json",
    )
    assert r.status_code == 200
    assert "access_token" in r.get_json()

    headers = {"Authorization": f"Bearer {token}"}
    r = client.post(
        "/api/posts",
        data=json.dumps(
            {
                "title": "Hello",
                "body": "Blog body text",
                "category_id": None,
            }
        ),
        content_type="application/json",
        headers=headers,
    )
    assert r.status_code == 201
    post_id = r.get_json()["id"]

    r = client.get("/api/posts?page=1")
    assert r.status_code == 200
    body = r.get_json()
    assert body["per_page"] == 20
    assert body["page"] == 1
    assert len(body["items"]) >= 1

    r = client.get(f"/api/posts/{post_id}")
    assert r.status_code == 200
    assert r.get_json()["title"] == "Hello"


def test_search_requires_q(client):
    r = client.get("/api/search")
    assert r.status_code == 400
    r = client.get("/api/search?q=")
    assert r.status_code == 400


def test_invalid_payload_422_or_400(client):
    r = client.post(
        "/api/auth/register",
        data=json.dumps({"email": "not-an-email", "password": "short", "name": ""}),
        content_type="application/json",
    )
    assert r.status_code == 422
