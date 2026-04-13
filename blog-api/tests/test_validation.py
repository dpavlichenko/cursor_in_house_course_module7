import json


def test_register_invalid_payload_returns_422(client):
    r = client.post(
        "/api/auth/register",
        data=json.dumps(
            {"email": "bad", "password": "short", "name": ""}
        ),
        content_type="application/json",
    )
    assert r.status_code == 422


def test_create_post_without_jwt_returns_401(client):
    r = client.post(
        "/api/posts",
        data=json.dumps(
            {"title": "x", "body": "y", "category_id": None}
        ),
        content_type="application/json",
    )
    assert r.status_code == 401
