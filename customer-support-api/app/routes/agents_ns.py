from flask import request
from flask_jwt_extended import get_jwt_identity, jwt_required
from flask_restx import Namespace, Resource

from app.extensions import db
from app.models import Ticket, User
from app.schemas import TicketDumpSchema, UserDumpSchema
from app.services.rbac import is_admin
from app.utils.errors import prd_error

ns = Namespace("agents", description="Agents", path="/agents")


def _current_user():
    uid = int(get_jwt_identity())
    return db.session.get(User, uid)


@ns.route("")
class AgentList(Resource):
    @jwt_required()
    def get(self):
        user = _current_user()
        if not user or user.role not in ("agent", "admin"):
            return prd_error("Forbidden", "FORBIDDEN", 403)
        rows = User.query.filter_by(role="agent").order_by(User.id.asc()).all()
        return [UserDumpSchema().dump(u) for u in rows], 200


@ns.route("/<int:agent_id>/tickets")
@ns.param("agent_id", "Agent user id")
class AgentTickets(Resource):
    @jwt_required()
    def get(self, agent_id):
        user = _current_user()
        if not user:
            return prd_error("Not found", "NOT_FOUND", 404)
        agent = db.session.get(User, agent_id)
        if not agent or agent.role != "agent":
            return prd_error("Agent not found", "NOT_FOUND", 404)
        if user.role == "admin":
            pass
        elif user.role == "agent":
            if user.id != agent_id:
                return prd_error("Forbidden", "FORBIDDEN", 403)
        else:
            return prd_error("Forbidden", "FORBIDDEN", 403)
        q = Ticket.query.filter_by(assigned_to_id=agent_id).order_by(
            Ticket.created_at.desc()
        )
        page = request.args.get("page", default=1, type=int)
        per_page = 20
        pagination = q.paginate(page=page, per_page=per_page, error_out=False)
        return (
            {
                "items": [TicketDumpSchema().dump(t) for t in pagination.items],
                "page": pagination.page,
                "per_page": pagination.per_page,
                "total": pagination.total,
            },
            200,
        )


@ns.route("/<int:agent_id>/availability")
@ns.param("agent_id", "Agent user id")
class AgentAvailability(Resource):
    @jwt_required()
    def put(self, agent_id):
        user = _current_user()
        if not user:
            return prd_error("Not found", "NOT_FOUND", 404)
        agent = db.session.get(User, agent_id)
        if not agent or agent.role != "agent":
            return prd_error("Agent not found", "NOT_FOUND", 404)
        if not is_admin(user) and user.id != agent_id:
            return prd_error("Forbidden", "FORBIDDEN", 403)
        body = request.get_json(silent=True) or {}
        st = body.get("availability_status")
        if st not in ("available", "busy", "offline"):
            return prd_error(
                "Invalid availability",
                "VALIDATION_ERROR",
                400,
                {"availability_status": ["invalid"]},
            )
        agent.availability_status = st
        db.session.commit()
        return UserDumpSchema().dump(agent), 200
