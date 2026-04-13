"""FR-035 email notifications (FR-003, FR-007, FR-014, FR-018, SLA)."""

from __future__ import annotations

from flask import current_app
from flask_mail import Message

from app.extensions import mail


def _send(subject: str, recipients: list[str], body: str) -> None:
    if not recipients:
        return
    msg = Message(
        subject=subject,
        recipients=recipients,
        body=body,
        sender=current_app.config.get("MAIL_DEFAULT_SENDER"),
    )
    mail.send(msg)


def notify_ticket_created(customer_email: str, ticket_number: str, subject: str) -> None:
    _send(
        f"Ticket {ticket_number} received",
        [customer_email],
        f"Your support ticket {ticket_number} has been created.\nSubject: {subject}\n",
    )


def notify_agent_assigned(agent_email: str, ticket_number: str, subject: str) -> None:
    _send(
        f"Ticket {ticket_number} assigned to you",
        [agent_email],
        f"You have been assigned ticket {ticket_number}.\nSubject: {subject}\n",
    )


def notify_status_change(
    customer_email: str | None,
    agent_email: str | None,
    ticket_number: str,
    old_status: str,
    new_status: str,
) -> None:
    body = (
        f"Ticket {ticket_number} status changed from {old_status} to {new_status}.\n"
    )
    recipients = []
    if customer_email:
        recipients.append(customer_email)
    if agent_email and agent_email not in recipients:
        recipients.append(agent_email)
    _send(f"Ticket {ticket_number} updated", recipients, body)


def notify_new_comment(
    recipients: list[str], ticket_number: str, preview: str
) -> None:
    _send(
        f"New comment on {ticket_number}",
        recipients,
        f"Ticket {ticket_number} has a new comment:\n{preview[:500]}\n",
    )


def notify_sla_event(recipients: list[str], ticket_number: str, kind: str) -> None:
    _send(
        f"SLA {kind}: {ticket_number}",
        recipients,
        f"Ticket {ticket_number}: SLA {kind}.\n",
    )
