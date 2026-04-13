import re


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200


def test_register_and_me(client):
    r = client.post(
        "/api/auth/register",
        json={
            "name": "New",
            "email": "newuser@example.com",
            "password": "password12",
        },
        content_type="application/json",
    )
    assert r.status_code == 201
    token = r.get_json()["access_token"]
    r = client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert r.status_code == 200
    assert r.get_json()["email"] == "newuser@example.com"


def test_login(client, h_cust):
    r = client.get("/api/auth/me", headers=h_cust)
    assert r.status_code == 200


def test_missing_token_401(client):
    r = client.get("/api/tickets")
    assert r.status_code == 401
    assert r.get_json()["code"] == "UNAUTHORIZED"


def test_create_ticket_201_and_number_pattern(client, h_cust):
    r = client.post(
        "/api/tickets",
        json={
            "subject": "Need help with login issue",
            "description": "This is a detailed description of at least twenty chars.",
            "priority": "medium",
            "category": "technical",
            "customer_email": "cust@example.com",
        },
        headers=h_cust,
    )
    assert r.status_code == 201
    tn = r.get_json()["ticket_number"]
    assert re.match(r"^TICK-\d{8}-\d{4}$", tn)


def test_validation_subject_too_short(client, h_cust):
    r = client.post(
        "/api/tickets",
        json={
            "subject": "bad",
            "description": "This is a detailed description of at least twenty chars.",
            "priority": "medium",
            "category": "technical",
            "customer_email": "cust@example.com",
        },
        headers=h_cust,
    )
    assert r.status_code == 400
    assert r.get_json()["code"] == "VALIDATION_ERROR"


def test_customer_email_must_match_account(client, h_cust):
    r = client.post(
        "/api/tickets",
        json={
            "subject": "Valid subject line here",
            "description": "This is a detailed description of at least twenty chars.",
            "priority": "medium",
            "category": "technical",
            "customer_email": "other@example.com",
        },
        headers=h_cust,
    )
    assert r.status_code == 403


def test_customer_cannot_read_other_ticket(client, h_cust, h_admin):
    tid = client.post(
        "/api/tickets",
        json={
            "subject": "Admin created ticket subject",
            "description": "This is a detailed description of at least twenty chars.",
            "priority": "low",
            "category": "general",
            "customer_email": "other@example.com",
        },
        headers=h_admin,
    ).get_json()["id"]
    r = client.get(f"/api/tickets/{tid}", headers=h_cust)
    assert r.status_code == 404


def test_agent_sees_queue(client, h_agent, h_cust):
    client.post(
        "/api/tickets",
        json={
            "subject": "Queue ticket subject line",
            "description": "This is a detailed description of at least twenty chars.",
            "priority": "high",
            "category": "technical",
            "customer_email": "cust@example.com",
        },
        headers=h_cust,
    )
    r = client.get("/api/tickets", headers=h_agent)
    assert r.status_code == 200
    assert r.get_json()["total"] >= 1


def test_admin_assigns_agent(client, h_admin, h_agent, h_cust):
    tid = client.post(
        "/api/tickets",
        json={
            "subject": "Assign me please subject",
            "description": "This is a detailed description of at least twenty chars.",
            "priority": "medium",
            "category": "technical",
            "customer_email": "cust@example.com",
        },
        headers=h_cust,
    ).get_json()["id"]
    aid = client.get("/api/auth/me", headers=h_agent).get_json()["id"]
    r = client.post(
        f"/api/tickets/{tid}/assign",
        json={"agent_id": aid},
        headers=h_admin,
    )
    assert r.status_code == 200
    assert r.get_json()["status"] == "assigned"
    assert r.get_json()["assigned_to_id"] == aid


def test_status_transition_valid(client, h_admin, h_cust, h_agent):
    tid = client.post(
        "/api/tickets",
        json={
            "subject": "Status flow ticket subj",
            "description": "This is a detailed description of at least twenty chars.",
            "priority": "medium",
            "category": "technical",
            "customer_email": "cust@example.com",
        },
        headers=h_cust,
    ).get_json()["id"]
    aid = client.get("/api/auth/me", headers=h_agent).get_json()["id"]
    client.post(
        f"/api/tickets/{tid}/assign",
        json={"agent_id": aid},
        headers=h_admin,
    )
    r = client.put(
        f"/api/tickets/{tid}/status",
        json={"new_status": "in_progress"},
        headers=h_agent,
    )
    assert r.status_code == 200
    assert r.get_json()["status"] == "in_progress"


def test_status_transition_invalid(client, h_cust):
    tid = client.post(
        "/api/tickets",
        json={
            "subject": "Invalid transition here",
            "description": "This is a detailed description of at least twenty chars.",
            "priority": "medium",
            "category": "technical",
            "customer_email": "cust@example.com",
        },
        headers=h_cust,
    ).get_json()["id"]
    r = client.put(
        f"/api/tickets/{tid}/status",
        json={"new_status": "resolved"},
        headers=h_cust,
    )
    assert r.status_code == 403


def test_priority_requires_reason_and_role(client, h_agent, h_cust):
    tid = client.post(
        "/api/tickets",
        json={
            "subject": "Priority change ticket subj",
            "description": "This is a detailed description of at least twenty chars.",
            "priority": "medium",
            "category": "technical",
            "customer_email": "cust@example.com",
        },
        headers=h_cust,
    ).get_json()["id"]
    r = client.put(
        f"/api/tickets/{tid}/priority",
        json={"new_priority": "high"},
        headers=h_agent,
    )
    assert r.status_code == 400
    r = client.put(
        f"/api/tickets/{tid}/priority",
        json={"new_priority": "high", "reason": "escalated by customer impact"},
        headers=h_cust,
    )
    assert r.status_code == 403


def test_priority_change_agent(client, h_admin, h_cust, h_agent):
    tid = client.post(
        "/api/tickets",
        json={
            "subject": "Priority agent ticket subj",
            "description": "This is a detailed description of at least twenty chars.",
            "priority": "medium",
            "category": "technical",
            "customer_email": "cust@example.com",
        },
        headers=h_cust,
    ).get_json()["id"]
    aid = client.get("/api/auth/me", headers=h_agent).get_json()["id"]
    client.post(
        f"/api/tickets/{tid}/assign",
        json={"agent_id": aid},
        headers=h_admin,
    )
    r = client.put(
        f"/api/tickets/{tid}/priority",
        json={"new_priority": "urgent", "reason": "production outage"},
        headers=h_agent,
    )
    assert r.status_code == 200
    assert r.get_json()["priority"] == "urgent"


def test_comments_public_and_internal(client, h_admin, h_cust, h_agent):
    tid = client.post(
        "/api/tickets",
        json={
            "subject": "Comment ticket subject line",
            "description": "This is a detailed description of at least twenty chars.",
            "priority": "medium",
            "category": "technical",
            "customer_email": "cust@example.com",
        },
        headers=h_cust,
    ).get_json()["id"]
    aid = client.get("/api/auth/me", headers=h_agent).get_json()["id"]
    client.post(
        f"/api/tickets/{tid}/assign",
        json={"agent_id": aid},
        headers=h_admin,
    )
    client.post(
        f"/api/tickets/{tid}/comments",
        json={"content": "Public reply from agent", "is_internal": False},
        headers=h_agent,
    )
    client.post(
        f"/api/tickets/{tid}/comments",
        json={"content": "Internal note", "is_internal": True},
        headers=h_agent,
    )
    cust_comments = client.get(
        f"/api/tickets/{tid}/comments", headers=h_cust
    ).get_json()
    assert len(cust_comments) == 1
    agent_comments = client.get(
        f"/api/tickets/{tid}/comments", headers=h_agent
    ).get_json()
    assert len(agent_comments) == 2


def test_delete_ticket_admin_only(client, h_cust, h_admin):
    tid = client.post(
        "/api/tickets",
        json={
            "subject": "Delete candidate ticket subj",
            "description": "This is a detailed description of at least twenty chars.",
            "priority": "low",
            "category": "general",
            "customer_email": "cust@example.com",
        },
        headers=h_cust,
    ).get_json()["id"]
    assert client.delete(f"/api/tickets/{tid}", headers=h_cust).status_code == 403
    assert client.delete(f"/api/tickets/{tid}", headers=h_admin).status_code == 204


def test_history_contains_assignment(client, h_admin, h_cust, h_agent):
    tid = client.post(
        "/api/tickets",
        json={
            "subject": "History ticket subject here",
            "description": "This is a detailed description of at least twenty chars.",
            "priority": "medium",
            "category": "technical",
            "customer_email": "cust@example.com",
        },
        headers=h_cust,
    ).get_json()["id"]
    aid = client.get("/api/auth/me", headers=h_agent).get_json()["id"]
    client.post(
        f"/api/tickets/{tid}/assign",
        json={"agent_id": aid},
        headers=h_admin,
    )
    h = client.get(f"/api/tickets/{tid}/history", headers=h_agent).get_json()
    assert len(h["assignments"]) >= 1


def test_register_duplicate_conflict(client):
    r = client.post(
        "/api/auth/register",
        json={
            "name": "Dup",
            "email": "cust@example.com",
            "password": "password12",
        },
        content_type="application/json",
    )
    assert r.status_code == 409


def test_dashboard_admin(client, h_admin, h_cust):
    client.post(
        "/api/tickets",
        json={
            "subject": "Dash ticket subject line",
            "description": "This is a detailed description of at least twenty chars.",
            "priority": "medium",
            "category": "technical",
            "customer_email": "cust@example.com",
        },
        headers=h_cust,
    )
    r = client.get("/api/admin/dashboard", headers=h_admin)
    assert r.status_code == 200
    assert r.get_json()["total_tickets"] >= 1


def test_agents_list(client, h_agent):
    r = client.get("/api/agents", headers=h_agent)
    assert r.status_code == 200
    assert isinstance(r.get_json(), list)


def test_auto_assign(client, h_admin, h_cust):
    tid = client.post(
        "/api/tickets",
        json={
            "subject": "Auto assign ticket subject",
            "description": "This is a detailed description of at least twenty chars.",
            "priority": "medium",
            "category": "technical",
            "customer_email": "cust@example.com",
        },
        headers=h_cust,
    ).get_json()["id"]
    r = client.post(f"/api/tickets/{tid}/auto-assign", headers=h_admin)
    assert r.status_code == 200
    assert r.get_json()["assigned_to_id"] is not None


def test_agent_self_assign_queue(client, h_agent, h_cust):
    tid = client.post(
        "/api/tickets",
        json={
            "subject": "Self assign ticket subject",
            "description": "This is a detailed description of at least twenty chars.",
            "priority": "low",
            "category": "technical",
            "customer_email": "cust@example.com",
        },
        headers=h_cust,
    ).get_json()["id"]
    aid = client.get("/api/auth/me", headers=h_agent).get_json()["id"]
    r = client.post(
        f"/api/tickets/{tid}/assign",
        json={"agent_id": aid},
        headers=h_agent,
    )
    assert r.status_code == 200
