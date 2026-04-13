"""FR-006: auto-assign by workload, expertise, availability."""

from __future__ import annotations

from app.models import Ticket, User


def pick_agent_for_ticket(category: str) -> User | None:
    agents = (
        User.query.filter_by(role="agent", availability_status="available")
        .order_by(User.id.asc())
        .all()
    )
    if not agents:
        return None

    open_like = [
        "open",
        "assigned",
        "in_progress",
        "waiting",
        "reopened",
    ]

    def workload_count(u: User) -> int:
        return Ticket.query.filter(
            Ticket.assigned_to_id == u.id,
            Ticket.status.in_(open_like),
        ).count()

    def sort_key(u: User):
        areas = u.expertise_areas or []
        cat_penalty = 0 if category in areas else 1
        return (workload_count(u), cat_penalty, u.id)

    return min(agents, key=sort_key)
