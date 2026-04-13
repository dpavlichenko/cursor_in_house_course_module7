from flask import request
from flask_jwt_extended import get_jwt_identity, jwt_required
from flask_restx import Namespace, Resource

from app.extensions import db
from app.models import User
from app.schemas import UserDumpSchema
from app.services.rbac import is_admin
from app.utils.errors import prd_error

ns = Namespace("users", description="Users", path="/users")


def _current_user():
    uid = int(get_jwt_identity())
    return db.session.get(User, uid)


@ns.route("")
class UserList(Resource):
    @jwt_required()
    def get(self):
        user = _current_user()
        if not user or not is_admin(user):
            return prd_error("Forbidden", "FORBIDDEN", 403)
        rows = User.query.order_by(User.id.asc()).all()
        return [UserDumpSchema().dump(u) for u in rows], 200


@ns.route("/<int:user_id>")
@ns.param("user_id", "User id")
class UserDetail(Resource):
    @jwt_required()
    def get(self, user_id):
        user = _current_user()
        if not user:
            return prd_error("Not found", "NOT_FOUND", 404)
        target = db.session.get(User, user_id)
        if not target:
            return prd_error("User not found", "NOT_FOUND", 404)
        if not is_admin(user) and user.id != user_id:
            return prd_error("Forbidden", "FORBIDDEN", 403)
        return UserDumpSchema().dump(target), 200

    @jwt_required()
    def put(self, user_id):
        user = _current_user()
        if not user:
            return prd_error("Not found", "NOT_FOUND", 404)
        target = db.session.get(User, user_id)
        if not target:
            return prd_error("User not found", "NOT_FOUND", 404)
        if not is_admin(user) and user.id != user_id:
            return prd_error("Forbidden", "FORBIDDEN", 403)
        body = request.get_json(silent=True) or {}
        if "name" in body:
            target.name = body["name"]
        if is_admin(user):
            if "availability_status" in body and target.role == "agent":
                target.availability_status = body["availability_status"]
            if "expertise_areas" in body and target.role == "agent":
                target.expertise_areas = body["expertise_areas"]
        elif target.role == "agent" and "availability_status" in body:
            target.availability_status = body["availability_status"]
        else:
            if set(body.keys()) - {"name"}:
                return prd_error("Forbidden", "FORBIDDEN", 403)
        db.session.commit()
        return UserDumpSchema().dump(target), 200
