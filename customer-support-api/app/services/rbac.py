"""FR-032 / FR-033 RBAC helpers."""

from __future__ import annotations

from app.models import Ticket, User


def get_role() -> str | None:
    from flask_jwt_extended import get_jwt

    return get_jwt().get("role")


def get_user_id() -> int:
    from flask_jwt_extended import get_jwt_identity

    return int(get_jwt_identity())


def can_view_ticket(user: User, ticket: Ticket) -> bool:
    if user.role == "admin":
        return True
    if user.role == "customer":
        return ticket.customer_id == user.id or ticket.customer_email == user.email
    if user.role == "agent":
        if ticket.assigned_to_id == user.id:
            return True
        if ticket.assigned_to_id is None and ticket.status == "open":
            return True
        return False
    return False


def can_modify_ticket(user: User, ticket: Ticket) -> bool:
    if user.role == "admin":
        return True
    if user.role == "agent":
        return ticket.assigned_to_id == user.id or (
            ticket.assigned_to_id is None and ticket.status == "open"
        )
    if user.role == "customer":
        return ticket.customer_id == user.id or ticket.customer_email == user.email
    return False


def is_agent_or_admin(user: User) -> bool:
    return user.role in ("agent", "admin")


def is_admin(user: User) -> bool:
    return user.role == "admin"
