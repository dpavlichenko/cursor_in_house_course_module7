import os
import uuid
from datetime import datetime, timezone

from flask import current_app, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from flask_restx import Namespace, Resource
from marshmallow import ValidationError
from sqlalchemy.exc import IntegrityError
from werkzeug.utils import secure_filename

from app.extensions import db
from app.models import Attachment, Comment, Ticket, TicketHistory, User
from app.schemas import (
    AssignSchema,
    CommentCreateSchema,
    CommentDumpSchema,
    PriorityUpdateSchema,
    StatusUpdateSchema,
    TicketCreateSchema,
    TicketDumpSchema,
    TicketUpdateSchema,
)
from app.services import notifications
from app.services.auto_assign import pick_agent_for_ticket
from app.services.rbac import can_modify_ticket, can_view_ticket, is_admin
from app.services.ticket_number import allocate_ticket_number
from app.routes.tickets_helpers import (
    assign_agent,
    change_ticket_status,
    refresh_sla_notifications,
    recompute_sla,
    system_assigner,
    ticket_query_for_user,
)
from app.services.sla import apply_sla_deadlines
from app.utils.errors import prd_error, prd_validation_errors
from app.utils.sanitize import sanitize_comment_text

ALLOWED_EXT = {".pdf", ".jpg", ".jpeg", ".png", ".doc", ".docx"}
MAX_ATTACHMENTS = 3
MAX_FILE_SIZE = 5 * 1024 * 1024

ns = Namespace("tickets", description="Tickets", path="/tickets")


def _current_user():
    uid = int(get_jwt_identity())
    return db.session.get(User, uid)


def _get_ticket_for_user(ticket_id: int, user: User):
    ticket = db.session.get(Ticket, ticket_id)
    if not ticket:
        return None
    if not can_view_ticket(user, ticket):
        return None
    return ticket


def _dump_comment(c: Comment):
    data = CommentDumpSchema().dump(c)
    data["author_name"] = c.user.name if c.user else ""
    return data


@ns.route("")
class TicketCollection(Resource):
    @jwt_required()
    def get(self):
        user = _current_user()
        if not user:
            return prd_error("User not found", "NOT_FOUND", 404)
        page = request.args.get("page", default=1, type=int)
        if page < 1:
            return prd_error("Invalid page", "VALIDATION_ERROR", 400, {"page": ["min 1"]})
        q = ticket_query_for_user(user)
        if request.args.get("status"):
            q = q.filter(Ticket.status == request.args["status"])
        if request.args.get("priority"):
            q = q.filter(Ticket.priority == request.args["priority"])
        if request.args.get("category"):
            q = q.filter(Ticket.category == request.args["category"])
        if request.args.get("customer_email"):
            q = q.filter(Ticket.customer_email == request.args["customer_email"])
        if request.args.get("assigned_to_id", type=int):
            q = q.filter(Ticket.assigned_to_id == request.args["assigned_to_id"])
        q_kw = request.args.get("q")
        if q_kw:
            like = f"%{q_kw}%"
            q = q.filter(
                or_(
                    Ticket.subject.ilike(like),
                    Ticket.description.ilike(like),
                    Ticket.ticket_number.ilike(like),
                )
            )
        q = q.order_by(Ticket.created_at.desc())
        per_page = current_app.config["TICKETS_PER_PAGE"]
        pagination = q.paginate(page=page, per_page=per_page, error_out=False)
        items = [
            TicketDumpSchema().dump(t) for t in pagination.items
        ]
        return (
            {
                "items": items,
                "page": pagination.page,
                "per_page": pagination.per_page,
                "total": pagination.total,
            },
            200,
        )

    @jwt_required()
    def post(self):
        user = _current_user()
        if not user:
            return prd_error("User not found", "NOT_FOUND", 404)
        try:
            data = TicketCreateSchema().load(request.get_json(silent=True) or {})
        except ValidationError as err:
            return prd_validation_errors("Validation failed", err.messages)

        if user.role == "customer" and data["customer_email"].lower() != user.email:
            return prd_error(
                "Customer email must match your account",
                "FORBIDDEN",
                403,
            )

        for attempt in range(5):
            try:
                num = allocate_ticket_number()
                now = datetime.now(timezone.utc)
                r_due, res_due = apply_sla_deadlines(data["priority"], now)
                ticket = Ticket(
                    ticket_number=num,
                    subject=data["subject"],
                    description=data["description"],
                    status="open",
                    priority=data["priority"],
                    category=data["category"],
                    customer_email=data["customer_email"].lower(),
                    customer_id=user.id if user.role == "customer" else None,
                    sla_response_due_at=r_due,
                    sla_resolution_due_at=res_due,
                )
                db.session.add(ticket)
                db.session.flush()

                if data.get("auto_assign"):
                    agent = pick_agent_for_ticket(data["category"])
                    if agent:
                        assigner = system_assigner() or agent
                        assign_agent(ticket, agent, assigner, send_mail=False)

                db.session.commit()
                if ticket.customer_email:
                    notifications.notify_ticket_created(
                        ticket.customer_email,
                        ticket.ticket_number,
                        ticket.subject,
                    )
                if ticket.assignee:
                    notifications.notify_agent_assigned(
                        ticket.assignee.email,
                        ticket.ticket_number,
                        ticket.subject,
                    )
                return TicketDumpSchema().dump(ticket), 201
            except IntegrityError:
                db.session.rollback()
                if attempt == 4:
                    return prd_error(
                        "Could not allocate ticket number",
                        "INTERNAL_ERROR",
                        500,
                    )
        return prd_error("Could not create ticket", "INTERNAL_ERROR", 500)


@ns.route("/<int:ticket_id>")
@ns.param("ticket_id", "Ticket id")
class TicketDetail(Resource):
    @jwt_required()
    def get(self, ticket_id):
        user = _current_user()
        ticket = _get_ticket_for_user(ticket_id, user)
        if not ticket:
            return prd_error("Ticket not found", "NOT_FOUND", 404)
        refresh_sla_notifications(ticket)
        db.session.commit()
        return TicketDumpSchema().dump(ticket), 200

    @jwt_required()
    def put(self, ticket_id):
        user = _current_user()
        ticket = _get_ticket_for_user(ticket_id, user)
        if not ticket:
            return prd_error("Ticket not found", "NOT_FOUND", 404)
        if not can_modify_ticket(user, ticket):
            return prd_error("Cannot update this ticket", "FORBIDDEN", 403)
        try:
            data = TicketUpdateSchema().load(request.get_json(silent=True) or {})
        except ValidationError as err:
            return prd_validation_errors("Validation failed", err.messages)
        if not data:
            return prd_error("No fields to update", "VALIDATION_ERROR", 400)
        if user.role == "customer" and ticket.status in ("closed", "resolved"):
            return prd_error(
                "Cannot edit closed or resolved ticket",
                "FORBIDDEN",
                403,
            )
        if data.get("subject"):
            ticket.subject = data["subject"]
        if data.get("description"):
            ticket.description = data["description"]
        db.session.commit()
        return TicketDumpSchema().dump(ticket), 200

    @jwt_required()
    def delete(self, ticket_id):
        user = _current_user()
        if not is_admin(user):
            return prd_error("Admin only", "FORBIDDEN", 403)
        ticket = db.session.get(Ticket, ticket_id)
        if not ticket:
            return prd_error("Ticket not found", "NOT_FOUND", 404)
        db.session.delete(ticket)
        db.session.commit()
        return "", 204


@ns.route("/<int:ticket_id>/status")
@ns.param("ticket_id", "Ticket id")
class TicketStatus(Resource):
    @jwt_required()
    def put(self, ticket_id):
        user = _current_user()
        ticket = _get_ticket_for_user(ticket_id, user)
        if not ticket:
            return prd_error("Ticket not found", "NOT_FOUND", 404)
        if user.role == "customer":
            return prd_error("Customers cannot change status", "FORBIDDEN", 403)
        try:
            data = StatusUpdateSchema().load(request.get_json(silent=True) or {})
        except ValidationError as err:
            return prd_validation_errors("Validation failed", err.messages)
        ok, reason = change_ticket_status(ticket, data["new_status"], user)
        if not ok:
            return prd_error(
                f"Invalid status transition: {reason}",
                "VALIDATION_ERROR",
                400,
                {"new_status": [reason or "invalid"]},
            )
        db.session.commit()
        return TicketDumpSchema().dump(ticket), 200


@ns.route("/<int:ticket_id>/priority")
@ns.param("ticket_id", "Ticket id")
class TicketPriority(Resource):
    @jwt_required()
    def put(self, ticket_id):
        user = _current_user()
        if user.role not in ("agent", "admin"):
            return prd_error("Agents or admins only", "FORBIDDEN", 403)
        ticket = _get_ticket_for_user(ticket_id, user)
        if not ticket:
            return prd_error("Ticket not found", "NOT_FOUND", 404)
        try:
            data = PriorityUpdateSchema().load(request.get_json(silent=True) or {})
        except ValidationError as err:
            return prd_validation_errors("Validation failed", err.messages)
        old = ticket.priority
        ticket.priority = data["new_priority"]
        recompute_sla(ticket, data["new_priority"])
        db.session.add(
            TicketHistory(
                ticket_id=ticket.id,
                user_id=user.id,
                action="priority_change",
                old_value=old,
                new_value=data["new_priority"],
                note=data["reason"],
            )
        )
        db.session.commit()
        return TicketDumpSchema().dump(ticket), 200


@ns.route("/<int:ticket_id>/assign")
@ns.param("ticket_id", "Ticket id")
class TicketAssign(Resource):
    @jwt_required()
    def post(self, ticket_id):
        user = _current_user()
        try:
            data = AssignSchema().load(request.get_json(silent=True) or {})
        except ValidationError as err:
            return prd_validation_errors("Validation failed", err.messages)
        ticket = db.session.get(Ticket, ticket_id)
        if not ticket:
            return prd_error("Ticket not found", "NOT_FOUND", 404)
        agent = db.session.get(User, data["agent_id"])
        if not agent or agent.role != "agent":
            return prd_error("Invalid agent", "VALIDATION_ERROR", 400)

        if user.role == "admin":
            if not can_view_ticket(user, ticket):
                return prd_error("Ticket not found", "NOT_FOUND", 404)
            assign_agent(ticket, agent, user, send_mail=True)
            db.session.commit()
            return TicketDumpSchema().dump(ticket), 200

        if user.role == "agent":
            if data["agent_id"] != user.id:
                return prd_error(
                    "Agents may only self-assign from queue",
                    "FORBIDDEN",
                    403,
                )
            if ticket.assigned_to_id is not None:
                return prd_error("Ticket already assigned", "CONFLICT", 409)
            if ticket.status != "open":
                return prd_error(
                    "Only open unassigned tickets",
                    "VALIDATION_ERROR",
                    400,
                )
            assign_agent(ticket, agent, user, send_mail=True)
            db.session.commit()
            return TicketDumpSchema().dump(ticket), 200

        return prd_error("Forbidden", "FORBIDDEN", 403)


@ns.route("/<int:ticket_id>/auto-assign")
@ns.param("ticket_id", "Ticket id")
class TicketAutoAssign(Resource):
    @jwt_required()
    def post(self, ticket_id):
        user = _current_user()
        if user.role not in ("agent", "admin"):
            return prd_error("Forbidden", "FORBIDDEN", 403)
        ticket = _get_ticket_for_user(ticket_id, user)
        if not ticket:
            return prd_error("Ticket not found", "NOT_FOUND", 404)
        agent = pick_agent_for_ticket(ticket.category)
        if not agent:
            return prd_error("No available agent", "NOT_FOUND", 404)
        assigner = system_assigner() or user
        assign_agent(ticket, agent, assigner, send_mail=True)
        db.session.commit()
        return TicketDumpSchema().dump(ticket), 200


@ns.route("/<int:ticket_id>/comments")
@ns.param("ticket_id", "Ticket id")
class TicketComments(Resource):
    @jwt_required()
    def get(self, ticket_id):
        user = _current_user()
        ticket = _get_ticket_for_user(ticket_id, user)
        if not ticket:
            return prd_error("Ticket not found", "NOT_FOUND", 404)
        q = Comment.query.filter_by(ticket_id=ticket_id).order_by(
            Comment.created_at.asc()
        )
        rows = q.all()
        out = []
        for c in rows:
            if c.is_internal and user.role == "customer":
                continue
            out.append(_dump_comment(c))
        return out, 200

    @jwt_required()
    def post(self, ticket_id):
        user = _current_user()
        ticket = _get_ticket_for_user(ticket_id, user)
        if not ticket:
            return prd_error("Ticket not found", "NOT_FOUND", 404)
        try:
            data = CommentCreateSchema().load(request.get_json(silent=True) or {})
        except ValidationError as err:
            return prd_validation_errors("Validation failed", err.messages)
        internal = data.get("is_internal", False)
        if user.role == "customer":
            internal = False
        if internal and user.role not in ("agent", "admin"):
            return prd_error("Cannot create internal comment", "FORBIDDEN", 403)
        content = sanitize_comment_text(data["content"])
        c = Comment(
            ticket_id=ticket_id,
            user_id=user.id,
            content=content,
            is_internal=internal,
        )
        db.session.add(c)
        db.session.commit()
        recipients = []
        if ticket.customer_email:
            recipients.append(ticket.customer_email)
        if ticket.assignee and ticket.assignee.email:
            if ticket.assignee.email not in recipients:
                recipients.append(ticket.assignee.email)
        if not internal:
            notifications.notify_new_comment(
                recipients, ticket.ticket_number, content
            )
        else:
            recs = []
            if ticket.assignee:
                recs.append(ticket.assignee.email)
            for u in User.query.filter(User.role.in_(("agent", "admin"))).all():
                if u.email not in recs:
                    recs.append(u.email)
            notifications.notify_new_comment(
                recs, ticket.ticket_number, "[internal] " + content
            )
        return _dump_comment(c), 201


@ns.route("/<int:ticket_id>/history")
@ns.param("ticket_id", "Ticket id")
class TicketHistoryResource(Resource):
    @jwt_required()
    def get(self, ticket_id):
        user = _current_user()
        ticket = _get_ticket_for_user(ticket_id, user)
        if not ticket:
            return prd_error("Ticket not found", "NOT_FOUND", 404)
        assigns = [
            {
                "assigned_to_id": a.assigned_to_id,
                "assigned_by_id": a.assigned_by_id,
                "assigned_at": a.assigned_at.isoformat(),
            }
            for a in ticket.assignments
        ]
        hist = [
            {
                "action": h.action,
                "old_value": h.old_value,
                "new_value": h.new_value,
                "note": h.note,
                "user_id": h.user_id,
                "created_at": h.created_at.isoformat(),
            }
            for h in ticket.histories
        ]
        return {"assignments": assigns, "history": hist}, 200


@ns.route("/<int:ticket_id>/attachments")
@ns.param("ticket_id", "Ticket id")
class TicketAttachments(Resource):
    @jwt_required()
    def post(self, ticket_id):
        user = _current_user()
        ticket = _get_ticket_for_user(ticket_id, user)
        if not ticket:
            return prd_error("Ticket not found", "NOT_FOUND", 404)
        if not can_modify_ticket(user, ticket):
            return prd_error("Forbidden", "FORBIDDEN", 403)
        if "file" not in request.files:
            return prd_error("Missing file", "VALIDATION_ERROR", 400)
        f = request.files["file"]
        if Attachment.query.filter_by(ticket_id=ticket_id).count() >= MAX_ATTACHMENTS:
            return prd_error(
                "Maximum attachments reached",
                "VALIDATION_ERROR",
                400,
                {"file": [f"max {MAX_ATTACHMENTS} files"]},
            )
        name = secure_filename(f.filename or "")
        ext = os.path.splitext(name)[1].lower()
        if ext not in ALLOWED_EXT:
            return prd_error(
                "Invalid file type",
                "VALIDATION_ERROR",
                400,
                {"file": [f"allowed: {sorted(ALLOWED_EXT)}"]},
            )
        data = f.read()
        if len(data) > MAX_FILE_SIZE:
            return prd_error(
                "File too large",
                "VALIDATION_ERROR",
                400,
                {"file": ["max 5MB"]},
            )
        uid = str(uuid.uuid4())
        folder = os.path.join(current_app.config["UPLOAD_FOLDER"], uid)
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, name)
        with open(path, "wb") as out:
            out.write(data)
        att = Attachment(
            ticket_id=ticket_id,
            comment_id=None,
            filename=name,
            file_path=path,
            file_size=len(data),
            file_type=ext,
        )
        db.session.add(att)
        db.session.commit()
        return {
            "id": att.id,
            "filename": att.filename,
            "file_size": att.file_size,
            "file_type": att.file_type,
        }, 201
