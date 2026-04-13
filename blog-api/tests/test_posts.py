import json


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.get_json()["status"] == "ok"


def test_create_post(client, auth_headers):
    r = client.post(
        "/api/posts",
        data=json.dumps(
            {"title": "T1", "body": "Body text", "category_id": None}
        ),
        content_type="application/json",
        headers=auth_headers,
    )
    assert r.status_code == 201
    assert r.get_json()["title"] == "T1"


def test_list_posts_paginated_per_page_20(client, auth_headers):
    for i in range(3):
        client.post(
            "/api/posts",
            data=json.dumps(
                {"title": f"P{i}", "body": "x", "category_id": None}
            ),
            content_type="application/json",
            headers=auth_headers,
        )
    r = client.get("/api/posts?page=1")
    assert r.status_code == 200
    body = r.get_json()
    assert body["per_page"] == 20
    assert body["page"] == 1
    assert len(body["items"]) >= 3


def test_get_post_by_id(client, auth_headers):
    pid = client.post(
        "/api/posts",
        data=json.dumps(
            {"title": "Single", "body": "b", "category_id": None}
        ),
        content_type="application/json",
        headers=auth_headers,
    ).get_json()["id"]
    r = client.get(f"/api/posts/{pid}")
    assert r.status_code == 200
    assert r.get_json()["title"] == "Single"


def test_update_post_forbidden_for_non_owner(client, auth_headers, auth_headers_user2):
    pid = client.post(
        "/api/posts",
        data=json.dumps(
            {"title": "Mine", "body": "b", "category_id": None}
        ),
        content_type="application/json",
        headers=auth_headers,
    ).get_json()["id"]
    r = client.put(
        f"/api/posts/{pid}",
        data=json.dumps(
            {"title": "Hacked", "body": "b", "category_id": None}
        ),
        content_type="application/json",
        headers=auth_headers_user2,
    )
    assert r.status_code == 403


def test_delete_post(client, auth_headers):
    pid = client.post(
        "/api/posts",
        data=json.dumps(
            {"title": "Del", "body": "b", "category_id": None}
        ),
        content_type="application/json",
        headers=auth_headers,
    ).get_json()["id"]
    r = client.delete(f"/api/posts/{pid}", headers=auth_headers)
    assert r.status_code == 204
    assert client.get(f"/api/posts/{pid}").status_code == 404
