import json


def test_create_and_list_comments(client, auth_headers):
    pid = client.post(
        "/api/posts",
        data=json.dumps(
            {"title": "With comments", "body": "b", "category_id": None}
        ),
        content_type="application/json",
        headers=auth_headers,
    ).get_json()["id"]
    r = client.post(
        f"/api/posts/{pid}/comments",
        data=json.dumps({"content": "First comment"}),
        content_type="application/json",
        headers=auth_headers,
    )
    assert r.status_code == 201
    assert r.get_json()["content"] == "First comment"
    r = client.get(f"/api/posts/{pid}/comments")
    assert r.status_code == 200
    assert len(r.get_json()) == 1


def test_delete_comment_by_author(client, auth_headers):
    pid = client.post(
        "/api/posts",
        data=json.dumps(
            {"title": "C", "body": "b", "category_id": None}
        ),
        content_type="application/json",
        headers=auth_headers,
    ).get_json()["id"]
    cid = client.post(
        f"/api/posts/{pid}/comments",
        data=json.dumps({"content": "x"}),
        content_type="application/json",
        headers=auth_headers,
    ).get_json()["id"]
    r = client.delete(
        f"/api/posts/{pid}/comments/{cid}", headers=auth_headers
    )
    assert r.status_code == 204
