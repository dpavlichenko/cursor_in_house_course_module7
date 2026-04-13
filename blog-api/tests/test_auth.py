import json

from tests.conftest import register_json


def test_register_returns_user_and_token(client):
    r = register_json(client)
    assert r.status_code == 201
    data = r.get_json()
    assert "access_token" in data
    assert data["user"]["email"] == "u1@example.com"


def test_login_returns_token(client):
    register_json(client)
    r = client.post(
        "/api/auth/login",
        data=json.dumps({"email": "u1@example.com", "password": "password12"}),
        content_type="application/json",
    )
    assert r.status_code == 200
    assert "access_token" in r.get_json()


def test_register_duplicate_email(client):
    assert register_json(client).status_code == 201
    r = register_json(client)
    assert r.status_code == 400
