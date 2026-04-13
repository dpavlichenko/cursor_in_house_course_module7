from flask_jwt_extended import get_jwt_identity, jwt_required
from flask_restx import Namespace, Resource
from sqlalchemy import func, select

from app.extensions import db
from app.models import Ticket, User
from app.services.rbac import is_admin
from app.utils.errors import prd_error

ns = Namespace("admin", description="Admin", path="/admin")


def _current_user():
    uid = int(get_jwt_identity())
    return db.session.get(User, uid)


@ns.route("/dashboard")
class AdminDashboard(Resource):
    @jwt_required()
    def get(self):
        user = _current_user()
        if not user or not is_admin(user):
            return prd_error("Forbidden", "FORBIDDEN", 403)
        total = db.session.scalar(select(func.count()).select_from(Ticket)) or 0
        rows = db.session.execute(
            select(Ticket.status, func.count(Ticket.id)).group_by(Ticket.status)
        ).all()
        by_status = {r[0]: r[1] for r in rows}
        return {
            "total_tickets": total,
            "by_status": by_status,
        }, 200
