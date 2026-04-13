import json

from app.extensions import cache
from app.services.cache_service import VERSION_KEY, get_posts_cache_version


def test_post_detail_not_stale_after_update(client, auth_headers):
    pid = client.post(
        "/api/posts",
        data=json.dumps(
            {"title": "Before", "body": "b", "category_id": None}
        ),
        content_type="application/json",
        headers=auth_headers,
    ).get_json()["id"]
    assert client.get(f"/api/posts/{pid}").get_json()["title"] == "Before"
    client.put(
        f"/api/posts/{pid}",
        data=json.dumps(
            {"title": "After", "body": "b", "category_id": None}
        ),
        content_type="application/json",
        headers=auth_headers,
    )
    assert client.get(f"/api/posts/{pid}").get_json()["title"] == "After"


def test_list_reflects_new_post_after_create(client, auth_headers):
    client.post(
        "/api/posts",
        data=json.dumps(
            {"title": "First", "body": "b", "category_id": None}
        ),
        content_type="application/json",
        headers=auth_headers,
    )
    titles = [p["title"] for p in client.get("/api/posts").get_json()["items"]]
    client.post(
        "/api/posts",
        data=json.dumps(
            {"title": "SecondLine", "body": "b", "category_id": None}
        ),
        content_type="application/json",
        headers=auth_headers,
    )
    titles2 = [p["title"] for p in client.get("/api/posts").get_json()["items"]]
    assert "SecondLine" in titles2
    assert len(titles2) >= len(titles)


def test_bump_posts_cache_increments_version(app, client, auth_headers):
    with app.app_context():
        cache.set(VERSION_KEY, 5, timeout=None)
        assert get_posts_cache_version() == 5
    client.post(
        "/api/posts",
        data=json.dumps(
            {"title": "V", "body": "b", "category_id": None}
        ),
        content_type="application/json",
        headers=auth_headers,
    )
    with app.app_context():
        assert get_posts_cache_version() == 6
