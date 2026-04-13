import json

import pytest

from app import create_app


@pytest.fixture
def app():
    return create_app("testing")


@pytest.fixture
def client(app):
    return app.test_client()


def register_json(client, email="u1@example.com", password="password12", name="U1"):
    return client.post(
        "/api/auth/register",
        data=json.dumps({"email": email, "password": password, "name": name}),
        content_type="application/json",
    )


@pytest.fixture
def auth_headers(client):
    r = register_json(client)
    assert r.status_code == 201
    token = r.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def auth_headers_user2(client):
    r = register_json(client, email="u2@example.com", name="User2")
    assert r.status_code == 201
    token = r.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
