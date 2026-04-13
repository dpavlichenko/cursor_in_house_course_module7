from datetime import datetime, timezone

from app.extensions import db


class Ticket(db.Model):
    __tablename__ = "tickets"

    id = db.Column(db.Integer, primary_key=True)
    ticket_number = db.Column(db.String(32), unique=True, nullable=False, index=True)
    subject = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(32), nullable=False, index=True)
    priority = db.Column(db.String(16), nullable=False, index=True)
    category = db.Column(db.String(64), nullable=False, index=True)
    customer_email = db.Column(db.String(255), nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    assigned_to_id = db.Column(
        db.Integer, db.ForeignKey("users.id"), nullable=True, index=True
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    resolved_at = db.Column(db.DateTime(timezone=True), nullable=True)
    closed_at = db.Column(db.DateTime(timezone=True), nullable=True)
    reopened_at = db.Column(db.DateTime(timezone=True), nullable=True)

    first_response_at = db.Column(db.DateTime(timezone=True), nullable=True)
    sla_response_due_at = db.Column(db.DateTime(timezone=True), nullable=True)
    sla_resolution_due_at = db.Column(db.DateTime(timezone=True), nullable=True)
    sla_breached_at = db.Column(db.DateTime(timezone=True), nullable=True)
    sla_warning_sent_at = db.Column(db.DateTime(timezone=True), nullable=True)

    customer = db.relationship(
        "User", foreign_keys=[customer_id], back_populates="tickets_owned"
    )
    assignee = db.relationship(
        "User", foreign_keys=[assigned_to_id], back_populates="tickets_assigned"
    )
    comments = db.relationship(
        "Comment",
        back_populates="ticket",
        lazy="dynamic",
        cascade="all, delete-orphan",
        order_by="Comment.created_at",
    )
    assignments = db.relationship(
        "Assignment",
        back_populates="ticket",
        cascade="all, delete-orphan",
        order_by="Assignment.assigned_at.desc()",
    )
    histories = db.relationship(
        "TicketHistory",
        back_populates="ticket",
        cascade="all, delete-orphan",
        order_by="TicketHistory.created_at.desc()",
    )
    attachments = db.relationship(
        "Attachment",
        back_populates="ticket",
        cascade="all, delete-orphan",
    )
