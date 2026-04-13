from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import or_

from app.extensions import db
from app.models import Assignment, Ticket, TicketHistory, User
from app.services import notifications
from app.services.sla import apply_sla_deadlines, is_sla_at_risk, is_sla_breached
from app.services.transitions import is_transition_allowed


def ticket_query_for_user(user: User):
    q = Ticket.query
    if user.role == "admin":
        return q
    if user.role == "customer":
        return q.filter(
            or_(
                Ticket.customer_id == user.id,
                Ticket.customer_email == user.email,
            )
        )
    if user.role == "agent":
        return q.filter(
            or_(
                Ticket.assigned_to_id == user.id,
                Ticket.assigned_to_id.is_(None),
            )
        )
    return q.filter(False)


def apply_status_side_effects(ticket: Ticket, new_status: str) -> None:
    now = datetime.now(timezone.utc)
    if new_status == "resolved":
        ticket.resolved_at = now
    elif new_status == "closed":
        ticket.closed_at = now
    elif new_status == "reopened":
        ticket.reopened_at = now
        ticket.closed_at = None
    elif new_status == "in_progress" and ticket.first_response_at is None:
        ticket.first_response_at = now


def change_ticket_status(
    ticket: Ticket, new_status: str, acting_user: User
) -> tuple[bool, str | None]:
    ok, reason = is_transition_allowed(
        ticket.status, new_status, ticket.closed_at
    )
    if not ok:
        return False, reason or "invalid_transition"
    old = ticket.status
    ticket.status = new_status
    apply_status_side_effects(ticket, new_status)
    db.session.add(
        TicketHistory(
            ticket_id=ticket.id,
            user_id=acting_user.id,
            action="status_change",
            old_value=old,
            new_value=new_status,
            note=None,
        )
    )
    agent_email = None
    if ticket.assignee:
        agent_email = ticket.assignee.email
    notifications.notify_status_change(
        ticket.customer_email,
        agent_email,
        ticket.ticket_number,
        old,
        new_status,
    )
    return True, None


def assign_agent(
    ticket: Ticket,
    agent: User,
    assigned_by: User,
    send_mail: bool = True,
) -> None:
    ticket.assigned_to_id = agent.id
    if ticket.status == "open":
        ticket.status = "assigned"
    db.session.add(
        Assignment(
            ticket_id=ticket.id,
            assigned_to_id=agent.id,
            assigned_by_id=assigned_by.id,
        )
    )
    if send_mail:
        notifications.notify_agent_assigned(
            agent.email, ticket.ticket_number, ticket.subject
        )


def system_assigner() -> User | None:
    return User.query.filter_by(role="admin").first()


def refresh_sla_notifications(ticket: Ticket) -> None:
    """Record breach / send warning emails once (FR-021, FR-035)."""
    now = datetime.now(timezone.utc)
    if ticket.sla_breached_at is None and is_sla_breached(
        now, ticket.sla_resolution_due_at
    ):
        ticket.sla_breached_at = now
        rec = []
        if ticket.assignee:
            rec.append(ticket.assignee.email)
        for u in User.query.filter_by(role="admin").all():
            if u.email not in rec:
                rec.append(u.email)
        notifications.notify_sla_event(rec, ticket.ticket_number, "breached")
    elif (
        ticket.sla_warning_sent_at is None
        and is_sla_at_risk(now, ticket.sla_resolution_due_at)
        and not is_sla_breached(now, ticket.sla_resolution_due_at)
    ):
        ticket.sla_warning_sent_at = now
        rec = []
        if ticket.assignee:
            rec.append(ticket.assignee.email)
        for u in User.query.filter_by(role="admin").all():
            if u.email not in rec:
                rec.append(u.email)
        notifications.notify_sla_event(rec, ticket.ticket_number, "approaching")


def recompute_sla(ticket: Ticket, new_priority: str) -> None:
    now = datetime.now(timezone.utc)
    r_due, res_due = apply_sla_deadlines(new_priority, now)
    ticket.sla_response_due_at = r_due
    ticket.sla_resolution_due_at = res_due
