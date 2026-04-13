import pytest

from app import create_app
from app.extensions import db
from app.models import User
from app.utils.passwords import hash_password


@pytest.fixture
def app():
    application = create_app("testing")
    with application.app_context():
        if User.query.count() == 0:
            db.session.add_all(
                [
                    User(
                        name="Cust",
                        email="cust@example.com",
                        password_hash=hash_password("password12"),
                        role="customer",
                        availability_status="offline",
                        expertise_areas=[],
                    ),
                    User(
                        name="Agent",
                        email="agent@example.com",
                        password_hash=hash_password("password12"),
                        role="agent",
                        availability_status="available",
                        expertise_areas=["technical"],
                    ),
                    User(
                        name="Admin",
                        email="admin@example.com",
                        password_hash=hash_password("password12"),
                        role="admin",
                        availability_status="offline",
                        expertise_areas=[],
                    ),
                ]
            )
            db.session.commit()
    yield application


@pytest.fixture
def client(app):
    return app.test_client()


def _token(client, email, password):
    r = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
        content_type="application/json",
    )
    assert r.status_code == 200
    return r.get_json()["access_token"]


@pytest.fixture
def h_cust(client):
    return {"Authorization": f"Bearer {_token(client, 'cust@example.com', 'password12')}"}


@pytest.fixture
def h_agent(client):
    return {"Authorization": f"Bearer {_token(client, 'agent@example.com', 'password12')}"}


@pytest.fixture
def h_admin(client):
    return {"Authorization": f"Bearer {_token(client, 'admin@example.com', 'password12')}"}
