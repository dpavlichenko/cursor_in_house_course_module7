import json


def test_categories_list_not_empty(client):
    r = client.get("/api/categories")
    assert r.status_code == 200
    names = [c["name"] for c in r.get_json()]
    assert "Technology" in names


def test_search_finds_post_by_keyword(client, auth_headers):
    client.post(
        "/api/posts",
        data=json.dumps(
            {
                "title": "UniqueKeywordXYZ",
                "body": "ignored",
                "category_id": None,
            }
        ),
        content_type="application/json",
        headers=auth_headers,
    )
    r = client.get("/api/search?q=UniqueKeywordXYZ")
    assert r.status_code == 200
    titles = [p["title"] for p in r.get_json()]
    assert "UniqueKeywordXYZ" in titles


def test_search_requires_nonempty_q(client):
    assert client.get("/api/search").status_code == 400
    assert client.get("/api/search?q=").status_code == 400
